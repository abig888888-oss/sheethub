"""
Data Validation Module for SheetHub

Validates extracted transactions, checks data quality, and provides
quality scoring and issue/warning reporting.
"""

from dataclasses import dataclass, asdict
from typing import List, Dict, Any, Tuple, Optional
from datetime import datetime
import re

@dataclass
class ValidationResult:
    """Result of transaction validation"""
    is_valid: bool
    quality_score: float  # 0-100
    issues: List[str]  # Critical issues that prevent processing
    warnings: List[str]  # Non-critical warnings
    metadata: Dict[str, Any]  # Additional metadata
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class TableDetectionResult:
    """Result from table detection"""
    def __init__(self, page_number: int, table_index: int, rows: int, cols: int,
                 preview: List[List[str]] = None, confidence: float = 0.9,
                 data: List[List[str]] = None):
        self.page_number = page_number
        self.table_index = table_index
        self.rows = rows
        self.cols = cols
        self.preview = preview or []
        self.confidence = confidence
        # The full extracted table. Keeping it here lets the caller delete the
        # source PDF immediately after detection instead of leaving bank
        # statements sitting on disk.
        self.data = data or []


def detect_tables_in_pdf(pdf_path: str) -> List[TableDetectionResult]:
    """
    Detect tables in a PDF file.
    
    Uses pdfplumber to extract tables from all pages.
    
    Args:
        pdf_path: Path to PDF file
    
    Returns:
        List of TableDetectionResult objects
    """
    try:
        import pdfplumber
    except ImportError:
        raise ImportError("pdfplumber required. Install: pip install pdfplumber")
    
    tables = []
    
    try:
        with pdfplumber.open(pdf_path) as pdf:
            for page_num, page in enumerate(pdf.pages):
                page_tables = page.extract_tables()
                if not page_tables:
                    continue
                
                for table_idx, table in enumerate(page_tables):
                    if not table or len(table) < 2:
                        continue
                    
                    rows = len(table)
                    cols = max(len(row) for row in table) if table else 0
                    
                    # Create preview
                    preview = table[:min(10, len(table))]

                    result = TableDetectionResult(
                        page_number=page_num,
                        table_index=table_idx,
                        rows=rows,
                        cols=cols,
                        preview=preview,
                        confidence=0.95,
                        data=table,
                    )
                    
                    tables.append(result)
    except Exception as e:
        print(f"[detect_tables_in_pdf] Error: {e}")
    
    return tables


def extract_table_from_pdf(pdf_path: str, page_number: int, table_index: int) -> Optional[List[List[str]]]:
    """
    Extract a specific table from a PDF.
    
    Args:
        pdf_path: Path to PDF file
        page_number: 0-indexed page number
        table_index: 0-indexed table index on the page
    
    Returns:
        List of rows (each row is list of cell strings), or None if not found
    """
    try:
        import pdfplumber
    except ImportError:
        raise ImportError("pdfplumber required")
    
    try:
        with pdfplumber.open(pdf_path) as pdf:
            if page_number >= len(pdf.pages):
                return None
            
            page = pdf.pages[page_number]
            tables = page.extract_tables()
            
            if not tables or table_index >= len(tables):
                return None
            
            return tables[table_index]
    except Exception as e:
        print(f"[extract_table_from_pdf] Error: {e}")
        return None


def identify_transaction_columns(table: List[List[str]]) -> Dict[str, int]:
    """
    Identify transaction columns (date, description, amount, etc.).
    
    Looks for column headers that match common patterns.
    
    Args:
        table: Table with headers in first row
    
    Returns:
        Dict mapping column names to column indices
    """
    if not table or len(table) < 1:
        return {}
    
    header_row = [str(cell).lower().strip() for cell in table[0]]
    columns = {}
    
    # Define patterns for common columns.
    # NOTE: debit and credit are detected SEPARATELY so that bank statements
    # with both columns keep the direction of every transaction.
    patterns = {
        "date": r"(date|transaction date|posted|time)",
        "description": r"(description|merchant|payee|name|account)",
        "balance": r"(balance|running balance|ending balance)",
        "reference": r"(reference|check number|check|ref|id|transaction id)",
    }
    
    for col_name, pattern in patterns.items():
        for idx, header in enumerate(header_row):
            if re.search(pattern, header):
                columns[col_name] = idx
                break

    # Direction columns (debit / credit) must be matched before the generic
    # "amount" column, otherwise the debit column wins and credits are lost.
    debit_idx = None
    credit_idx = None
    amount_idx = None
    for idx, header in enumerate(header_row):
        if debit_idx is None and re.search(r"\bdebit\b|withdrawal|withdrawals|money out|paid out", header):
            debit_idx = idx
        elif credit_idx is None and re.search(r"\bcredit\b|deposit|deposits|money in|paid in", header):
            credit_idx = idx
        elif amount_idx is None and re.search(r"^\s*(amount|value|transaction amount)\s*$", header):
            amount_idx = idx

    if debit_idx is not None:
        columns["debit"] = debit_idx
    if credit_idx is not None:
        columns["credit"] = credit_idx
    if amount_idx is not None:
        columns["amount"] = amount_idx
    elif debit_idx is not None and credit_idx is None:
        # Only a debit column: treat it as the signed amount column.
        columns["amount"] = debit_idx

    return columns


def extract_transactions_from_table(
    table: List[List[str]],
    columns: Dict[str, int]
) -> Tuple[List[Dict[str, Any]], List[str]]:
    """
    Extract transaction records from a table.
    
    Args:
        table: Table data
        columns: Mapping of column names to indices
    
    Returns:
        (list of transaction dicts, list of error messages)
    """
    transactions = []
    errors = []
    
    if len(table) < 2:
        errors.append("Table has fewer than 2 rows (no data)")
        return [], errors
    
    # Get column indices with defaults
    date_col = columns.get("date", 0)
    desc_col = columns.get("description", 1)
    amount_col = columns.get("amount", 2)
    debit_col = columns.get("debit")
    credit_col = columns.get("credit")
    has_direction_cols = debit_col is not None or credit_col is not None
    
    def _parse_money(raw: str):
        """Parse a money cell into a float, or None when it is not a number."""
        if raw is None:
            return None
        txt = str(raw).strip()
        if not txt:
            return None
        neg = False
        if txt.startswith("(") and txt.endswith(")"):
            neg = True
            txt = txt[1:-1]
        txt = txt.replace("$", "").replace(",", "").replace(" ", "").replace("USD", "")
        if txt.startswith("-"):
            neg = True
            txt = txt[1:]
        try:
            val = float(txt)
        except ValueError:
            import re as regex
            num_match = regex.search(r"-?\d+\.?\d*", txt)
            if not num_match:
                return None
            val = float(num_match.group())
        return -val if neg else val
    
    # Process data rows
    for row_idx in range(1, len(table)):
        row = table[row_idx]
        
        if len(row) <= max(amount_col, debit_col or 0, credit_col or 0):
            continue
        
        try:
            date_str = str(row[date_col] if date_col < len(row) else "").strip()
            desc_str = str(row[desc_col] if desc_col < len(row) else "").strip()
            
            if not desc_str:
                continue
            
            if has_direction_cols:
                debit_raw = str(row[debit_col]).strip() if debit_col is not None and debit_col < len(row) else ""
                credit_raw = str(row[credit_col]).strip() if credit_col is not None and credit_col < len(row) else ""
                debit_val = _parse_money(debit_raw)
                credit_val = _parse_money(credit_raw)
                
                if debit_val is not None and debit_val != 0:
                    # Money leaving the account -> negative
                    amount = -abs(debit_val)
                elif credit_val is not None and credit_val != 0:
                    # Money arriving -> positive
                    amount = abs(credit_val)
                else:
                    # Row carries no transaction (e.g. running balance only)
                    continue
            else:
                amount_raw = str(row[amount_col] if amount_col < len(row) else "").strip()
                if not amount_raw:
                    continue
                amount = _parse_money(amount_raw)
                if amount is None:
                    continue
            
            # Format date
            if date_str:
                try:
                    dt = datetime.strptime(date_str, "%m/%d/%Y")
                    date_str = dt.strftime("%Y-%m-%d")
                except ValueError:
                    try:
                        dt = datetime.strptime(date_str, "%m/%d/%y")
                        date_str = dt.strftime("%Y-%m-%d")
                    except ValueError:
                        pass  # Keep as-is
            
            transactions.append({
                "date": date_str,
                "description": desc_str,
                "amount": amount,
                "is_income": amount > 0,
            })
        
        except Exception as e:
            errors.append(f"Row {row_idx}: {str(e)[:100]}")
    
    if not transactions:
        errors.append("No valid transactions found in table")
    
    return transactions, errors


def validate_transactions(transactions: List[Dict[str, Any]]) -> ValidationResult:
    """
    Validate a list of transactions.
    
    Checks for data quality issues and computes quality score.
    
    Args:
        transactions: List of transaction dicts
    
    Returns:
        ValidationResult with score, issues, and warnings
    """
    issues = []
    warnings = []
    metadata = {
        "total_count": len(transactions),
        "valid_count": 0,
        "total_amount": 0.0,
        "date_format": "unknown",
        "has_empty_fields": False,
        "avg_description_length": 0.0,
    }
    
    if not transactions:
        return ValidationResult(
            is_valid=False,
            quality_score=0.0,
            issues=["No transactions found"],
            warnings=[],
            metadata=metadata
        )
    
    valid_count = 0
    total_desc_len = 0
    total_amount = 0.0
    
    for trans in transactions:
        try:
            date = trans.get("date", "")
            desc = trans.get("description", "")
            amount = trans.get("amount", 0)
            
            # Validate date format
            if date:
                try:
                    datetime.fromisoformat(date)
                except ValueError:
                    warnings.append(f"Unusual date format: {date}")
            else:
                warnings.append("Missing date in transaction")
            
            # Validate description
            if not desc or len(desc) < 2:
                warnings.append("Very short description")
                metadata["has_empty_fields"] = True
            else:
                total_desc_len += len(desc)
            
            # Validate amount
            if amount == 0:
                warnings.append("Zero amount transaction")
            elif abs(amount) < 0.01:
                warnings.append("Very small amount")
            
            total_amount += amount
            valid_count += 1
        
        except Exception as e:
            issues.append(f"Parse error: {str(e)}")
    
    metadata["valid_count"] = valid_count
    metadata["total_amount"] = total_amount
    if valid_count > 0:
        metadata["avg_description_length"] = total_desc_len / valid_count
    
    # Calculate quality score (0-100)
    score = 100.0
    
    # Deduct for issues
    score -= len(issues) * 20
    
    # Deduct for warnings
    score -= len(warnings) * 5
    
    # Deduct for low valid count
    if valid_count < len(transactions) * 0.5:
        score -= 20
    
    score = max(0.0, min(100.0, score))
    
    is_valid = len(issues) == 0 and score >= 50
    
    return ValidationResult(
        is_valid=is_valid,
        quality_score=score,
        issues=issues,
        warnings=warnings,
        metadata=metadata
    )

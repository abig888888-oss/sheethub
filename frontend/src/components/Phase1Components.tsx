// ===========================================================================
// Core UI Components for SheetHub Phase 1 & 2
// Multi-table detection, classification, validation, etc.
// ===========================================================================

"use client";
import React, { useState } from "react";

// ============================================================================
// 1. Quality Indicator - Shows data quality score and issues
// ============================================================================

export interface QualityData {
  quality_score: number; // 0-100
  issues: string[];
  warnings: string[];
  metadata: {
    total_transactions?: number;
    total_in?: number;
    total_out?: number;
    net_total?: number;
  };
}

export const QualityIndicator: React.FC<{ data: QualityData }> = ({ data }) => {
  const score = data.quality_score;
  
  const getColor = (score: number) => {
    if (score >= 90) return "#10b981"; // green
    if (score >= 70) return "#f59e0b"; // amber
    if (score >= 50) return "#f97316"; // orange
    return "#ef4444"; // red
  };
  
  const getLabel = (score: number) => {
    if (score >= 90) return "Excellent";
    if (score >= 70) return "Good";
    if (score >= 50) return "Fair";
    return "Poor";
  };
  
  return (
    <div style={{ 
      background: "#fff", 
      border: "1px solid #e2e8f0", 
      borderRadius: 12, 
      padding: "16px 20px",
      marginBottom: 16
    }}>
      <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 12 }}>
        <div style={{
          width: 60,
          height: 60,
          borderRadius: "50%",
          background: getColor(score),
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          fontSize: 24,
          fontWeight: 900,
          color: "#fff"
        }}>
          {Math.round(score)}
        </div>
        <div>
          <div style={{ fontSize: 16, fontWeight: 700, color: "#0f172a" }}>
            Data Quality: {getLabel(score)}
          </div>
          <div style={{ fontSize: 14, color: "#64748b", marginTop: 4 }}>
            {data.metadata.total_transactions || 0} transactions extracted
          </div>
        </div>
      </div>
      
      {/* Totals */}
      <div style={{ 
        display: "grid", 
        gridTemplateColumns: "1fr 1fr 1fr", 
        gap: 12, 
        marginBottom: 12,
        fontSize: 13
      }}>
        <div>
          <div style={{ color: "#64748b", marginBottom: 4 }}>Total In</div>
          <div style={{ fontSize: 16, fontWeight: 700, color: "#059669" }}>
            ${data.metadata.total_in?.toFixed(2) || "0.00"}
          </div>
        </div>
        <div>
          <div style={{ color: "#64748b", marginBottom: 4 }}>Total Out</div>
          <div style={{ fontSize: 16, fontWeight: 700, color: "#dc2626" }}>
            ${Math.abs(data.metadata.total_out || 0).toFixed(2)}
          </div>
        </div>
        <div>
          <div style={{ color: "#64748b", marginBottom: 4 }}>Net</div>
          <div style={{ 
            fontSize: 16, 
            fontWeight: 700, 
            color: data.metadata.net_total! >= 0 ? "#059669" : "#dc2626"
          }}>
            ${data.metadata.net_total?.toFixed(2) || "0.00"}
          </div>
        </div>
      </div>
      
      {/* Issues */}
      {data.issues.length > 0 && (
        <div style={{ marginBottom: 12 }}>
          <div style={{ fontSize: 12, fontWeight: 600, color: "#dc2626", marginBottom: 6 }}>
            ⚠️ Issues:
          </div>
          {data.issues.map((issue, i) => (
            <div key={i} style={{ fontSize: 12, color: "#7f1d1d", marginBottom: 4 }}>
              • {issue}
            </div>
          ))}
        </div>
      )}
      
      {/* Warnings */}
      {data.warnings.length > 0 && (
        <div>
          <div style={{ fontSize: 12, fontWeight: 600, color: "#f59e0b", marginBottom: 6 }}>
            ℹ️ Warnings:
          </div>
          {data.warnings.map((warning, i) => (
            <div key={i} style={{ fontSize: 12, color: "#92400e", marginBottom: 4 }}>
              • {warning}
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

// ============================================================================
// 2. Table Selector - User can select which tables to extract
// ============================================================================

export interface TableDetectionResult {
  page_number: number;
  table_index: number;
  rows: number;
  cols: number;
  preview: string[][];
  confidence: number;
}

interface TableSelectorProps {
  tables: TableDetectionResult[];
  selectedIndices: number[];
  onSelectionChange: (indices: number[]) => void;
}

export const TableSelector: React.FC<TableSelectorProps> = ({
  tables,
  selectedIndices,
  onSelectionChange,
}) => {
  const toggleTable = (idx: number) => {
    if (selectedIndices.includes(idx)) {
      onSelectionChange(selectedIndices.filter(i => i !== idx));
    } else {
      onSelectionChange([...selectedIndices, idx]);
    }
  };
  
  if (!tables.length) {
    return (
      <div style={{
        background: "#fef3c7",
        border: "1px solid #fcd34d",
        borderRadius: 12,
        padding: "12px 16px",
        color: "#92400e",
        fontSize: 14,
      }}>
        📋 No tables detected in this PDF. The file might not contain structured table data.
      </div>
    );
  }
  
  return (
    <div style={{
      background: "#fff",
      border: "1px solid #e2e8f0",
      borderRadius: 12,
      padding: "16px 20px",
      marginBottom: 16,
    }}>
      <div style={{ fontSize: 16, fontWeight: 700, marginBottom: 12, color: "#0f172a" }}>
        📊 {tables.length} table{tables.length !== 1 ? "s" : ""} detected
      </div>
      
      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(280px, 1fr))", gap: 12 }}>
        {tables.map((table, idx) => (
          <div
            key={idx}
            onClick={() => toggleTable(idx)}
            style={{
              border: selectedIndices.includes(idx) ? "2px solid #2563eb" : "1px solid #e2e8f0",
              borderRadius: 10,
              padding: 12,
              cursor: "pointer",
              background: selectedIndices.includes(idx) ? "#eff6ff" : "#f9fafb",
              transition: "all 0.2s",
            }}
          >
            <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 8 }}>
              <div style={{ fontSize: 12, fontWeight: 600, color: "#64748b" }}>
                Page {table.page_number}, Table {table.table_index + 1}
              </div>
              <input
                type="checkbox"
                checked={selectedIndices.includes(idx)}
                onChange={() => {}}
                style={{ cursor: "pointer" }}
              />
            </div>
            
            <div style={{ fontSize: 11, color: "#94a3b8", marginBottom: 8 }}>
              {table.rows} rows × {table.cols} columns
            </div>
            
            {/* Mini preview */}
            <div style={{
              fontSize: 11,
              background: "#fff",
              border: "1px solid #e2e8f0",
              borderRadius: 6,
              padding: 8,
              maxHeight: 100,
              overflow: "hidden",
              fontFamily: "monospace",
            }}>
              {table.preview.slice(0, 2).map((row, r) => (
                <div key={r} style={{ marginBottom: 4, lineHeight: 1.4 }}>
                  {row.slice(0, 3).map((cell, c) => (
                    <span key={c} style={{ marginRight: 8 }}>
                      {cell}
                    </span>
                  ))}
                  {row.length > 3 && "..."}
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

// ============================================================================
// 3. Transaction Classification Preview
// ============================================================================

export interface ClassifiedTransaction {
  date: string;
  description: string;
  amount: number;
  type: "credit" | "debit" | "transfer";
  category: string;
  merchant: string;
  is_duplicate: boolean;
  is_anomaly: boolean;
  anomaly_reason: string;
  confidence: number;
  flags: string[];
}

interface TransactionPreviewProps {
  transactions: ClassifiedTransaction[];
  onEdit?: (index: number, field: string, value: any) => void;
  onDelete?: (index: number) => void;
}

export const TransactionPreview: React.FC<TransactionPreviewProps> = ({
  transactions,
  onEdit,
  onDelete,
}) => {
  const [editingIndex, setEditingIndex] = useState<number | null>(null);
  
  if (!transactions.length) {
    return (
      <div style={{
        background: "#f0f9ff",
        border: "1px solid #bfdbfe",
        borderRadius: 12,
        padding: "12px 16px",
        color: "#1e40af",
        fontSize: 14,
      }}>
        No transactions found
      </div>
    );
  }
  
  const getCategoryColor = (category: string) => {
    const colors: Record<string, string> = {
      payroll: "#3b82f6",
      utilities: "#6366f1",
      food_dining: "#f59e0b",
      transportation: "#ec4899",
      entertainment: "#8b5cf6",
      shopping: "#06b6d4",
      business: "#10b981",
      medical: "#ef4444",
    };
    return colors[category] || "#64748b";
  };
  
  return (
    <div style={{
      background: "#fff",
      border: "1px solid #e2e8f0",
      borderRadius: 12,
      overflow: "hidden",
    }}>
      <div style={{ overflowX: "auto" }}>
        <table style={{
          width: "100%",
          fontSize: 13,
          borderCollapse: "collapse",
        }}>
          <thead>
            <tr style={{ background: "#f8fafc", borderBottom: "1px solid #e2e8f0" }}>
              <th style={{ padding: "12px", textAlign: "left", fontWeight: 600, color: "#475569" }}>Date</th>
              <th style={{ padding: "12px", textAlign: "left", fontWeight: 600, color: "#475569" }}>Description</th>
              <th style={{ padding: "12px", textAlign: "right", fontWeight: 600, color: "#475569" }}>Amount</th>
              <th style={{ padding: "12px", textAlign: "left", fontWeight: 600, color: "#475569" }}>Category</th>
              <th style={{ padding: "12px", textAlign: "left", fontWeight: 600, color: "#475569" }}>Status</th>
              <th style={{ padding: "12px", textAlign: "center", fontWeight: 600, color: "#475569" }}>Actions</th>
            </tr>
          </thead>
          <tbody>
            {transactions.map((trans, idx) => (
              <tr
                key={idx}
                style={{
                  borderBottom: "1px solid #f1f5f9",
                  background: trans.flags.length > 0 ? "#fef2f2" : "transparent",
                  opacity: editingIndex === idx ? 0.7 : 1,
                }}
              >
                <td style={{ padding: "12px", color: "#334155" }}>{trans.date}</td>
                <td style={{ padding: "12px", color: "#334155", maxWidth: 200, overflow: "hidden", textOverflow: "ellipsis" }}>
                  {trans.description}
                  {trans.flags.length > 0 && (
                    <div style={{ fontSize: 11, color: "#ef4444", marginTop: 2 }}>
                      {trans.flags.map(f => f.toUpperCase()).join(", ")}
                    </div>
                  )}
                </td>
                <td style={{
                  padding: "12px",
                  textAlign: "right",
                  fontWeight: 600,
                  color: trans.amount > 0 ? "#10b981" : "#ef4444",
                }}>
                  ${Math.abs(trans.amount).toFixed(2)}
                </td>
                <td style={{ padding: "12px" }}>
                  <span style={{
                    display: "inline-block",
                    background: getCategoryColor(trans.category),
                    color: "#fff",
                    padding: "4px 8px",
                    borderRadius: 4,
                    fontSize: 11,
                    fontWeight: 600,
                  }}>
                    {trans.category}
                  </span>
                </td>
                <td style={{ padding: "12px" }}>
                  <div style={{ fontSize: 11 }}>
                    {trans.flags.includes("duplicate") && "🔁 Duplicate"}
                    {trans.flags.includes("anomaly") && "⚠️ Anomaly"}
                    {trans.confidence < 0.7 && "❓ Low confidence"}
                  </div>
                </td>
                <td style={{ padding: "12px", textAlign: "center" }}>
                  <button
                    onClick={() => onDelete?.(idx)}
                    style={{
                      background: "none",
                      border: "none",
                      cursor: "pointer",
                      fontSize: 16,
                      padding: "4px 8px",
                    }}
                    title="Delete row"
                  >
                    🗑️
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};

// ============================================================================
// 4. Batch Upload Progress
// ============================================================================

export interface FileProgress {
  name: string;
  status: "pending" | "uploading" | "completed" | "failed";
  progress: number; // 0-100
  error?: string;
  pages?: number;
}

interface BatchUploadProgressProps {
  files: FileProgress[];
  totalProgress: number; // 0-100
}

export const BatchUploadProgress: React.FC<BatchUploadProgressProps> = ({
  files,
  totalProgress,
}) => {
  return (
    <div style={{
      background: "#fff",
      border: "1px solid #e2e8f0",
      borderRadius: 12,
      padding: "16px 20px",
      marginBottom: 16,
    }}>
      <div style={{ marginBottom: 16 }}>
        <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 8 }}>
          <div style={{ fontSize: 14, fontWeight: 700, color: "#0f172a" }}>
            Overall Progress
          </div>
          <div style={{ fontSize: 14, fontWeight: 700, color: "#2563eb" }}>
            {Math.round(totalProgress)}%
          </div>
        </div>
        <div style={{
          width: "100%",
          height: 8,
          background: "#e2e8f0",
          borderRadius: 999,
          overflow: "hidden",
        }}>
          <div style={{
            width: `${totalProgress}%`,
            height: "100%",
            background: "linear-gradient(90deg, #2563eb, #06b6d4)",
            transition: "width 0.3s",
          }} />
        </div>
      </div>
      
      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(200px, 1fr))", gap: 12 }}>
        {files.map((file, idx) => (
          <div
            key={idx}
            style={{
              background: "#f9fafb",
              border: "1px solid #e2e8f0",
              borderRadius: 10,
              padding: 12,
            }}
          >
            <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 6 }}>
              <div style={{ fontSize: 12, fontWeight: 600, color: "#334155", overflow: "hidden", textOverflow: "ellipsis" }}>
                {file.name}
              </div>
              <div style={{
                fontSize: 12,
                fontWeight: 600,
                color: file.status === "completed" ? "#10b981" : file.status === "failed" ? "#ef4444" : "#64748b",
              }}>
                {file.status === "pending" && "⏳"}
                {file.status === "uploading" && "📤"}
                {file.status === "completed" && "✅"}
                {file.status === "failed" && "❌"}
              </div>
            </div>
            
            {file.status === "uploading" && (
              <>
                <div style={{
                  width: "100%",
                  height: 4,
                  background: "#e2e8f0",
                  borderRadius: 999,
                  overflow: "hidden",
                  marginBottom: 6,
                }}>
                  <div style={{
                    width: `${file.progress}%`,
                    height: "100%",
                    background: "#2563eb",
                    transition: "width 0.2s",
                  }} />
                </div>
                <div style={{ fontSize: 11, color: "#64748b" }}>
                  {file.progress}%
                </div>
              </>
            )}
            
            {file.status === "failed" && (
              <div style={{ fontSize: 11, color: "#ef4444" }}>
                {file.error || "Upload failed"}
              </div>
            )}
            
            {file.status === "completed" && file.pages && (
              <div style={{ fontSize: 11, color: "#64748b" }}>
                {file.pages} pages
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
};

// ============================================================================
// 5. Download Options
// ============================================================================

interface DownloadOptionsProps {
  jobId: string;
  formats?: Array<{ label: string; value: string }>;
  onDownload?: (format: string) => void;
}

export const DownloadOptions: React.FC<DownloadOptionsProps> = ({
  jobId,
  formats = [
    { label: "Excel (XLSX)", value: "xlsx" },
    { label: "CSV", value: "csv" },
    { label: "JSON", value: "json" },
  ],
  onDownload,
}) => {
  return (
    <div style={{
      background: "#fff",
      border: "1px solid #e2e8f0",
      borderRadius: 12,
      padding: "16px 20px",
      marginBottom: 16,
    }}>
      <div style={{ fontSize: 14, fontWeight: 700, marginBottom: 12, color: "#0f172a" }}>
        📥 Download Results
      </div>
      
      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(120px, 1fr))", gap: 10 }}>
        {formats.map((fmt) => (
          <a
            key={fmt.value}
            href={`/api/download/${jobId}?fmt=${fmt.value}`}
            onClick={() => onDownload?.(fmt.value)}
            style={{
              display: "block",
              textAlign: "center",
              padding: "12px 16px",
              background: "#0f172a",
              color: "#fff",
              borderRadius: 8,
              textDecoration: "none",
              fontWeight: 600,
              fontSize: 13,
              cursor: "pointer",
              transition: "opacity 0.2s",
            }}
            onMouseEnter={(e) => (e.currentTarget.style.opacity = "0.9")}
            onMouseLeave={(e) => (e.currentTarget.style.opacity = "1")}
          >
            {fmt.label}
          </a>
        ))}
      </div>
    </div>
  );
};

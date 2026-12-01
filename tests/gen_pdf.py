from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib import colors
from datetime import datetime, timedelta
import os

# 创建输出文件夹
os.makedirs(r"C:\Users\Administrator\Desktop\github项目\test_pdfs", exist_ok=True)

# 生成 3 个示例银行账单 PDF
for i in range(1, 4):
    filename = rf"C:\Users\Administrator\Desktop\github项目\test_pdfs\Bank_Statement_{i}.pdf"
    
    doc = SimpleDocTemplate(filename, pagesize=letter)
    elements = []
    styles = getSampleStyleSheet()
    
    # 标题
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=18,
        textColor=colors.HexColor('#0f172a'),
        spaceAfter=12,
        alignment=1
    )
    elements.append(Paragraph(f"Chase Bank Statement - {datetime.now().strftime('%B %Y')}", title_style))
    elements.append(Spacer(1, 0.3*inch))
    
    # 账户信息
    acct_style = ParagraphStyle(
        'AccountInfo',
        parent=styles['Normal'],
        fontSize=10,
        textColor=colors.HexColor('#475569')
    )
    elements.append(Paragraph(f"Account Number: ****{1000+i}", acct_style))
    elements.append(Paragraph(f"Statement Period: {(datetime.now() - timedelta(days=30)).strftime('%m/%d/%Y')} - {datetime.now().strftime('%m/%d/%Y')}", acct_style))
    elements.append(Spacer(1, 0.2*inch))
    
    # 交易表格
    data = [
        ['Date', 'Description', 'Debit', 'Credit', 'Balance'],
        ['11/01/2026', 'Opening Balance', '', '', f'${5000 + i*1000:,.2f}'],
        ['11/05/2026', 'Payroll Deposit', '', f'${3500 + i*100:,.2f}', f'${8500 + i*1100:,.2f}'],
        ['11/06/2026', 'Electricity Bill', f'${150 + i*10:,.2f}', '', f'${8350 + i*1090:,.2f}'],
        ['11/08/2026', 'Grocery Store', f'${125.50:,.2f}', '', f'${8224.50 + i*1090:,.2f}'],
        ['11/10/2026', 'ATM Withdrawal', f'${200:,.2f}', '', f'${8024.50 + i*1090:,.2f}'],
        ['11/15/2026', 'Restaurant', f'${65.75:,.2f}', '', f'${7958.75 + i*1090:,.2f}'],
        ['11/20/2026', 'Transfer In', '', f'${500:,.2f}', f'${8458.75 + i*1090:,.2f}'],
        ['11/25/2026', 'Phone Bill', f'${89.99:,.2f}', '', f'${8368.76 + i*1090:,.2f}'],
        ['11/26/2026', 'Closing Balance', '', '', f'${8368.76 + i*1090:,.2f}'],
    ]
    
    table = Table(data, colWidths=[1.2*inch, 2*inch, 1*inch, 1*inch, 1.3*inch])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0f172a')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 12),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('FONTSIZE', (0, 1), (-1, -1), 9),
        ('RIGHTPADDING', (0, 0), (-1, -1), 10),
        ('LEFTPADDING', (0, 0), (-1, -1), 10),
    ]))
    
    elements.append(table)
    elements.append(Spacer(1, 0.3*inch))
    
    # 总结
    summary_style = ParagraphStyle(
        'Summary',
        parent=styles['Normal'],
        fontSize=10,
        textColor=colors.HexColor('#475569')
    )
    elements.append(Paragraph(f"<b>Opening Balance:</b> ${5000 + i*1000:,.2f}", summary_style))
    elements.append(Paragraph(f"<b>Total Credits:</b> ${4500 + i*100:,.2f}", summary_style))
    elements.append(Paragraph(f"<b>Total Debits:</b> ${630.24:,.2f}", summary_style))
    elements.append(Paragraph(f"<b>Closing Balance:</b> ${8368.76 + i*1090:,.2f}", summary_style))
    
    # 生成 PDF
    doc.build(elements)
    print(f"✅ 生成: {filename}")

print("\n✅ 完成！3 个测试 PDF 已生成到: C:\\Users\\Administrator\\Desktop\\github项目\\test_pdfs\\")

"""The owner's trade journal as an Excel file; it can also be uploaded to Google Sheets.
  python trade_journal.py     make it, or refresh only the 'Team paper trades' tab. 'My trades' is the owner's and is never rewritten."""
import pathlib, sqlite3
import pandas as pd
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation
from falcon.risk import MAX_OPEN, PCT, RISK
ROOT = pathlib.Path(__file__).resolve().parent; FILE = ROOT/'Falcon Peak trade journal.xlsx'; ROWS = 200; F, E = 5, ROWS + 4
NAME = {'F1': 'Market dip', 'F3': 'Breakout', 'F4': 'Gap up', 'F8': 'Smooth leaders'}; VERDICT = {'F1': 'Paper test', 'F8': 'Paper test', 'F3': 'Watch only', 'F4': 'Watch only'}
MINE = ['Date', 'Stock', 'Strategy', 'Grade', 'Risk %', 'Entry', 'Stop', 'Shares', 'Exit date', 'Exit price', 'Result (R)', 'Result ($)', 'Notes']
HEAD = PatternFill('solid', fgColor='1F3A5F'); INPUT = Font(name='Arial', size=10, color='0000FF'); TEXT = Font(name='Arial', size=10); BOLD = Font(name='Arial', size=10, bold=True)

def header(ws, row, names, widths):
    for k, (n, w) in enumerate(zip(names, widths), 1):
        c = ws.cell(row, k, n); c.font = Font(name='Arial', size=10, bold=True, color='FFFFFF'); c.fill = HEAD; c.alignment = Alignment(horizontal='center'); ws.column_dimensions[c.column_letter].width = w
    ws.freeze_panes = ws.cell(row + 1, 1)

def mine(ws):
    for k, (n, f, fmt) in enumerate((('Closed trades', f'=COUNT(K{F}:K{E})', '0'), ('Win rate', f'=IF(COUNT(K{F}:K{E})=0,"",COUNTIF(K{F}:K{E},">0")/COUNT(K{F}:K{E}))', '0%'), ('Average R', f'=IF(COUNT(K{F}:K{E})=0,"",AVERAGE(K{F}:K{E}))', '+0.00;-0.00;0.00'), ('Total $', f'=SUM(L{F}:L{E})', '#,##0.00'))):
        ws.cell(1, 2*k + 1, n).font = BOLD; c = ws.cell(1, 2*k + 2, f); c.font = BOLD; c.number_format = fmt
    ws['A2'] = 'Blue columns are yours to fill in; the rest is worked out. Put a partly sold trade on one row per sale. Results are before commission and swap.'; ws['A2'].font = TEXT
    ws['A3'] = f'Risk: {PCT:g}% on every trade, at most {MAX_OPEN} open at once. Grades D and F: no trade.'; ws['A3'].font = TEXT
    header(ws, 4, MINE, [13, 14, 17, 9, 11, 11, 11, 10, 13, 12, 12, 13, 40])
    for i in range(F, E + 1):
        g = f'UPPER(TRIM(D{i}))'; f = '"No trade"'
        for k, r in reversed(RISK.items()): f = f'IF({g}="{k}",{r/100:.4g},{f})'
        ws[f'E{i}'] = f'=IF(D{i}="","",{f})'; ws[f'K{i}'] = f'=IF(OR(F{i}="",G{i}="",J{i}="",F{i}=G{i}),"",(J{i}-F{i})/(F{i}-G{i}))'; ws[f'L{i}'] = f'=IF(OR(F{i}="",H{i}="",J{i}=""),"",(J{i}-F{i})*H{i})'
        for c in ws[i]: c.font = TEXT if c.column_letter in 'EKL' else INPUT
        for c, m in dict(A='yyyy-mm-dd', E='0.00%', F='#,##0.00', G='#,##0.00', H='#,##0.##', I='yyyy-mm-dd', J='#,##0.00', K='+0.00;-0.00;0.00', L='#,##0.00').items(): ws[f'{c}{i}'].number_format = m
    v = DataValidation(type='list', formula1='"' + ','.join([*RISK, 'D', 'F']) + '"', allow_blank=True); ws.add_data_validation(v); v.add(f'D{F}:D{E}')

def team(ws):
    d = lambda v: pd.Timestamp(v).to_pydatetime() if v else None; c = sqlite3.connect(f"file:{(ROOT/'data/journal.db').as_posix()}?mode=ro", uri=True)
    T = c.execute("select entry_at,sym,fam,entry,stop,status,exit_at,exit,R from paper_r2 where book='ftmo' and status in ('open','closed') order by entry_at, sym").fetchall()
    ws['A1'] = f'Simulated trades, no real money. Updated {pd.Timestamp.now():%Y-%m-%d %H:%M} local time. R is after costs; open trades show R so far.'; ws['A1'].font = TEXT
    header(ws, 2, ['Entry date', 'Stock', 'Strategy', 'Verdict', 'Entry', 'Stop', 'Status', 'Exit date', 'Exit price', 'R'], [13, 10, 17, 13, 11, 11, 10, 13, 12, 9])
    for i, (e, s, f, p, st, k, x, q, r) in enumerate(T, 3):
        for j, (v, m) in enumerate(((d(e), 'yyyy-mm-dd'), (s, None), (NAME.get(f, f), None), (VERDICT.get(f, ''), None), (p, '#,##0.00'), (st, '#,##0.00'), (k, None), (d(x), 'yyyy-mm-dd'), (q, '#,##0.00'), (r, '+0.00;-0.00;0.00')), 1):
            y = ws.cell(i, j, v); y.font = TEXT
            if m: y.number_format = m
    return len(T)

if __name__ == '__main__':
    if FILE.exists():
        w = load_workbook(FILE)
        if 'Team paper trades' in w.sheetnames: del w['Team paper trades']
    else: w = Workbook(); w.active.title = 'My trades'; mine(w.active)
    n = team(w.create_sheet('Team paper trades')); w.save(FILE); print(FILE.name, n, 'team trades')

import os
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
import config
from data_handler import read_table, guess_columns, validate, load_existing, FIELDS
from locker import make_lockers, draw
from excel_export import save_excel, save_csvs
from pdf_export import save_pdf, layout

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title('학생회 사물함 배정')
        self.geometry('1100x760')
        self.df = None
        self.source_paths = set()
        self.mapping = {}
        self.valid, self.issues, self.existing = [], [], []
        self.assigned, self.waiting, self.empty = [], [], []
        self.confirmed = False
        self.rows = tk.StringVar(value=config.ROWS)
        self.cols = tk.StringVar(value=str(config.COLUMNS))
        self.start_col = tk.StringVar(value=str(config.START_COLUMN))
        self.excluded = tk.StringVar()
        self.pattern = tk.StringVar(value=config.STUDENT_ID_PATTERN)
        self.status = tk.StringVar(value='신청 파일을 불러오세요.')
        self.summary = tk.StringVar(value='배정 결과 없음')
        self.font_path = tk.StringVar()
        self.dimensions = [tk.StringVar(value='' if v is None else str(v)) for v in (config.LABEL_WIDTH, config.LABEL_HEIGHT, config.LABEL_GAP_X, config.LABEL_GAP_Y, config.PAGE_MARGIN)]
        self.build()

    def build(self):
        top = ttk.LabelFrame(self, text='1. 신청자 관리')
        top.pack(fill='x', padx=8, pady=4)
        for label, command in [('신청 파일 불러오기', self.load), ('열 선택 / 검증', self.select_columns), ('기존 배정 Excel 불러오기', self.load_previous), ('중복·오류 확인', self.show_issues)]:
            ttk.Button(top, text=label, command=command).pack(side='left', padx=3, pady=4)
        ttk.Label(top, text='학번 정규식:').pack(side='left')
        ttk.Entry(top, textvariable=self.pattern, width=16).pack(side='left')
        ttk.Label(self, textvariable=self.status).pack(anchor='w', padx=10)
        settings = ttk.LabelFrame(self, text='2. 사물함 관리')
        settings.pack(fill='x', padx=8, pady=4)
        for label, var, width in [('행 (예: ABCDE)', self.rows, 12), ('시작 번호', self.start_col, 5), ('마지막 번호', self.cols, 5), ('제외 번호 (쉼표 구분)', self.excluded, 24)]:
            ttk.Label(settings, text=label).pack(side='left', padx=3)
            ttk.Entry(settings, textvariable=var, width=width).pack(side='left')
        ttk.Button(settings, text='사용 가능 수 확인', command=self.count_lockers).pack(side='left', padx=5)
        alloc = ttk.LabelFrame(self, text='3. 무작위 배정')
        alloc.pack(fill='x', padx=8, pady=4)
        for label, cmd in [('배정 / 재추첨', self.run_draw), ('배정 확정', self.confirm), ('결과 확인', self.show_result)]:
            ttk.Button(alloc, text=label, command=cmd).pack(side='left', padx=4, pady=4)
        ttk.Label(alloc, textvariable=self.summary).pack(side='left', padx=8)
        output = ttk.LabelFrame(self, text='4. 결과 파일 생성')
        output.pack(fill='x', padx=8, pady=4)
        for label, cmd in [('Excel 저장', self.export_excel), ('CSV 저장', self.export_csv), ('PDF 생성', self.export_pdf), ('한글 글꼴 선택', self.choose_font)]:
            ttk.Button(output, text=label, command=cmd).pack(side='left', padx=3, pady=4)
        dimensions = ttk.Frame(self)
        dimensions.pack(fill='x', padx=8)
        for label, var in zip(['명찰 가로 mm', '세로 mm', '가로 간격 mm', '세로 간격 mm', '페이지 여백 mm'], self.dimensions):
            ttk.Label(dimensions, text=label).pack(side='left', padx=3)
            ttk.Entry(dimensions, textvariable=var, width=6).pack(side='left')
        self.tree = ttk.Treeview(self, show='headings')
        self.tree.pack(fill='both', expand=True, padx=8, pady=8)
        ttk.Label(self, text='※ PDF 인쇄 시 배율을 ‘실제 크기 / 100%’로 설정하세요. 원본 파일은 수정하지 않습니다.').pack(anchor='w', padx=8)

    def guarded(self, fn):
        try: fn()
        except Exception as e: messagebox.showerror('오류', str(e), parent=self)

    def list_rows(self, rows, fields):
        self.tree.delete(*self.tree.get_children())
        self.tree['columns'] = fields
        for f in fields:
            self.tree.heading(f, text=f)
            self.tree.column(f, width=130, stretch=True)
        for row in rows: self.tree.insert('', 'end', values=[row.get(f, '') for f in fields])

    def unlock(self):
        if self.confirmed and not messagebox.askyesno('확인', '확정된 배정을 변경할 수 있습니다. 계속하시겠습니까?'): return False
        if self.confirmed:
            self.existing = list(self.assigned)
        self.confirmed = False
        self.assigned, self.waiting, self.empty = [], [], []
        self.summary.set('배정 결과 없음')
        return True

    def load(self):
        path = filedialog.askopenfilename(filetypes=[('신청 파일', '*.csv *.xlsx')])
        if not path: return
        def action():
            df = read_table(path)
            if not self.unlock(): return
            self.df = df
            self.source_paths.add(os.path.normcase(os.path.abspath(path)))
            self.mapping = guess_columns(df.columns)
            self.select_columns()
        self.guarded(action)

    def select_columns(self):
        if self.df is None: return
        win = tk.Toplevel(self)
        win.title('신청 열 선택')
        choices = [''] + list(self.df.columns)
        variables = {}
        for row, field in enumerate(FIELDS):
            ttk.Label(win, text=field + (' (선택)' if field == '타임스탬프' else '')).grid(row=row, column=0, padx=5, pady=5)
            variables[field] = tk.StringVar(value=self.mapping.get(field, ''))
            ttk.Combobox(win, textvariable=variables[field], values=choices, state='readonly', width=40).grid(row=row, column=1)
        def apply():
            mapping = {k: v.get() for k, v in variables.items()}
            selected = [v for v in mapping.values() if v]
            if any(not mapping[x] for x in FIELDS[1:]) or len(selected) != len(set(selected)):
                messagebox.showerror('오류', '학번, 이름, 전화번호에 서로 다른 열을 선택하세요.', parent=win); return
            try: valid, issues = validate(self.df, mapping, self.pattern.get(), [x['학번'] for x in self.existing])
            except Exception as e: messagebox.showerror('오류', str(e), parent=win); return
            self.mapping, self.valid, self.issues = mapping, valid, issues
            self.status.set(f'전체 {len(self.df)}건 | 중복 {sum(x["구분"] == "중복" for x in issues)}건 | 오류 {sum(x["구분"] == "오류" for x in issues)}건 | 유효 {len(valid)}건')
            self.list_rows(valid, FIELDS)
            win.destroy()
        ttk.Button(win, text='검증', command=apply).grid(row=len(FIELDS), columnspan=2, pady=8)

    def load_previous(self):
        path = filedialog.askopenfilename(filetypes=[('Excel 파일', '*.xlsx')])
        if not path: return
        def action():
            records = load_existing(path)
            lockers = self.lockers()
            if any(r['사물함 번호'] not in lockers for r in records): raise ValueError('기존 배정에 현재 범위 밖 또는 제외된 사물함이 있습니다. 설정을 먼저 변경하세요.')
            if not messagebox.askyesno('기존 배정', f'{len(records)}명의 기존 배정을 불러옵니다. 현재 작업 내용을 교체할까요?'): return
            self.existing = records
            self.assigned = list(records)
            self.waiting = []
            self.empty = [x for x in lockers if x not in {r['사물함 번호'] for r in records}]
            self.source_paths.add(os.path.normcase(os.path.abspath(path)))
            self.df = None; self.valid = []; self.issues = []; self.confirmed = True
            self.update_summary(); self.show_result()
        self.guarded(action)

    def lockers(self): return make_lockers(self.rows.get(), self.cols.get(), self.excluded.get(), self.start_col.get())
    def count_lockers(self): self.guarded(lambda: messagebox.showinfo('사물함', f'사용 가능: {len(self.lockers())}개'))
    def show_issues(self): self.list_rows(self.issues, ['행', '구분', '사유'] + FIELDS)
    def show_result(self): self.list_rows(self.assigned, ['사물함 번호', '학번', '이름', '전화번호'])
    def update_summary(self): self.summary.set(f'배정 {len(self.assigned)}명 | 대기 {len(self.waiting)}명 | 빈 사물함 {len(self.empty)}개' + (' | 확정' if self.confirmed else ' | 미확정'))

    def run_draw(self):
        def action():
            if self.confirmed:
                messagebox.showinfo('확정됨', '확정된 결과입니다. 추가 신청 파일을 불러오면 기존 배정을 유지합니다.'); return
            if self.df is None: raise ValueError('신청 파일을 먼저 불러오세요.')
            self.valid, self.issues = validate(self.df, self.mapping, self.pattern.get(), [x['학번'] for x in self.existing])
            if not self.valid: raise ValueError('배정할 유효 신청자가 없습니다. 중복·오류 목록을 확인하세요.')
            self.assigned, self.waiting, self.empty = draw(self.valid, self.lockers(), self.existing)
            self.update_summary(); self.show_result()
        self.guarded(action)

    def confirm(self):
        if not self.assigned and not self.waiting: messagebox.showerror('오류', '먼저 배정하세요.'); return
        if messagebox.askyesno('배정 확정', '현재 배정을 확정하시겠습니까?'):
            self.confirmed = True; self.update_summary()

    def require_confirmed(self):
        if not self.confirmed: raise ValueError('먼저 배정 결과를 확정하세요.')
        used = {x['사물함 번호'] for x in self.assigned}
        if not used <= set(self.lockers()): raise ValueError('현재 설정과 확정된 배정이 일치하지 않습니다. 설정을 복원하세요.')
        self.empty = [x for x in self.lockers() if x not in used]

    def protect_sources(self, paths):
        if any(os.path.normcase(os.path.abspath(path)) in self.source_paths for path in paths):
            raise ValueError('불러온 원본 파일에는 저장할 수 없습니다. 다른 위치 또는 이름을 선택하세요.')

    def export_excel(self):
        def action():
            self.require_confirmed()
            path = filedialog.asksaveasfilename(defaultextension='.xlsx', initialfile='사물함 배정결과.xlsx', filetypes=[('Excel', '*.xlsx')])
            if path:
                self.protect_sources([path])
                save_excel(path, self.assigned, self.waiting, self.empty); messagebox.showinfo('완료', 'Excel을 저장했습니다.')
        self.guarded(action)

    def export_csv(self):
        def action():
            self.require_confirmed()
            path = filedialog.askdirectory(title='CSV 저장 폴더 선택')
            if path:
                self.protect_sources([os.path.join(path, name) for name in ['사물함 배정결과.csv', '사물함 대기자.csv']])
                if any(os.path.exists(os.path.join(path, name)) for name in ['사물함 배정결과.csv', '사물함 대기자.csv']) and not messagebox.askyesno('덮어쓰기', '기존 CSV 파일을 덮어쓸까요?'): return
                save_csvs(path, self.assigned, self.waiting); messagebox.showinfo('완료', 'CSV 두 파일을 저장했습니다.')
        self.guarded(action)

    def choose_font(self):
        path = filedialog.askopenfilename(filetypes=[('TrueType 글꼴', '*.ttf')])
        if path: self.font_path.set(path)

    def export_pdf(self):
        def action():
            self.require_confirmed()
            if not self.assigned: raise ValueError('출력할 배정자가 없습니다.')
            try: dimensions = [float(v.get()) for v in self.dimensions]
            except ValueError: raise ValueError('명찰 크기, 간격, 여백을 모두 mm 단위로 입력하세요.')
            *_, cols, rows = layout(*dimensions)
            path = filedialog.asksaveasfilename(defaultextension='.pdf', initialfile='사물함 명찰.pdf', filetypes=[('PDF', '*.pdf')])
            if path:
                self.protect_sources([path])
                save_pdf(path, self.assigned, dimensions, self.font_path.get())
                if messagebox.askyesno('완료', f'페이지당 {cols * rows}개 명찰을 저장했습니다. 파일을 여시겠습니까?'): os.startfile(path)
        self.guarded(action)

if __name__ == '__main__':
    App().mainloop()

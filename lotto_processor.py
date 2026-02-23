
import pandas as pd
import os

class LottoProcessor:
    def __init__(self, file_path):
        self.file_path = file_path
        self.df = None
        self.history_set = set()
        self.number_weights = {}

    def load_and_process(self):
        if not os.path.exists(self.file_path):
            raise FileNotFoundError(f"File not found: {self.file_path}")

        print(f"Loading data from {self.file_path}...")
        try:
            raw_df = pd.read_excel(self.file_path)
        except Exception as e:
            print(f"read_excel failed ({e}), trying HTML parsing...")
            try:
                dfs = pd.read_html(self.file_path)
                if dfs:
                    raw_df = dfs[0]
            except Exception as e2:
                raise ValueError(f"Failed to read Excel file: {e2}")

        if raw_df is None or raw_df.empty:
            raise ValueError("Dataframe is empty after loading.")

        # 보너스 컬럼 기준으로 앞 6개가 당첨번호
        bonus_idx = list(raw_df.columns).index('보너스')
        num_cols = list(raw_df.columns[bonus_idx-6 : bonus_idx])

        # 회차 + 당첨번호 6개만 추출
        num_col_names = ['번호1', '번호2', '번호3', '번호4', '번호5', '번호6']
        self.df = raw_df[['회차'] + num_cols].copy()
        self.df.columns = ['회차'] + num_col_names

        # 타입 정리
        self.df['회차'] = pd.to_numeric(self.df['회차'], errors='coerce')
        self.df = self.df.dropna(subset=['회차'])
        self.df['회차'] = self.df['회차'].astype(int)
        for c in num_col_names:
            self.df[c] = self.df[c].astype(int)

        # 원본이 이미 순차정렬되어 있으므로 그대로 튜플로 변환
        self.df['SortedNumbers'] = self.df[num_col_names].apply(
            lambda row: tuple(row), axis=1
        )

        # 중복 회차 체크: {콤비네이션: [회차 리스트]}
        history_map = {}
        for _, row in self.df.iterrows():
            nums = row['SortedNumbers']
            draw_no = row['회차']
            if nums not in history_map:
                history_map[nums] = []
            history_map[nums].append(draw_no)

        # 중복 회차 컬럼 추가 (자기 자신 제외)
        self.df['DuplicateOf'] = self.df.apply(
            lambda row: [d for d in history_map[row['SortedNumbers']] if d != row['회차']] or None,
            axis=1
        )

        # Build History Set
        self.history_set = set(history_map.keys())

        # Calculate Frequencies (for weights)
        all_numbers = []
        for col in num_col_names:
            all_numbers.extend(self.df[col].tolist())

        freq_series = pd.Series(all_numbers).astype(int).value_counts()
        self.number_weights = {i: 0 for i in range(1, 46)}
        for num, count in freq_series.items():
            self.number_weights[num] = count

        print("Data processing complete.")
        return self.df

    def get_latest_draw(self):
        return self.df['회차'].max()

    def get_history_set(self):
        return self.history_set

    def get_weights(self):
        return self.number_weights

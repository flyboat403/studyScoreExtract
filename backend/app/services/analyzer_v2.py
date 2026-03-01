import pandas as pd
import numpy as np
from typing import Dict, Optional, Tuple
import logging

logger = logging.getLogger(__name__)

class ScoreAnalyzerV2:
    def __init__(self, df_clean: pd.DataFrame) -> None:
        """Initialize with cleaned dataframe."""
        self.df: pd.DataFrame = df_clean.copy()
        
        logger.info(f"ScoreAnalyzer initialized with df shape: {self.df.shape}")
        if not self.df.empty:
            logger.info(f"Columns: {self.df.columns.tolist()}")
            logger.info(f"Subject unique values: {self.df['subject'].unique().tolist() if 'subject' in self.df.columns else 'No subject column'}")
            logger.info(f"Sample data:\n{self.df.head().to_string()}")
        
        self.df['value'] = pd.to_numeric(self.df['value'], errors='coerce')
        self._dynamic_thresholds: Optional[Dict[str, Dict[str, float]]] = None
        self._class_performance: Optional[pd.DataFrame] = None

    def calculate_dynamic_thresholds(self, ratio_g: float = 0.6, ratio_e: float = 0.15) -> Dict[str, Dict[str, float]]:
        """Calculate dynamic thresholds for each subject."""
        thresholds: Dict[str, Dict[str, float]] = {}
        for subject in self.df['subject'].unique():
            subject_scores = self.df[self.df['subject'] == subject]['value'].dropna()
            if len(subject_scores) > 0:
                d_g = subject_scores.quantile(1 - ratio_g)
                d_e = subject_scores.quantile(1 - ratio_e)
                thresholds[subject] = {
                    'd_g': round(float(d_g), 2),
                    'd_e': round(float(d_e), 2),
                    'count': len(subject_scores)
                }
        self._dynamic_thresholds = thresholds
        return thresholds

    def calculate_class_performance(self) -> pd.DataFrame:
        """Calculate performance statistics by class and subject."""
        if self._dynamic_thresholds is None:
            self.calculate_dynamic_thresholds()

        if self._dynamic_thresholds is None:
            return pd.DataFrame()

        results = []
        for (cls, subject), group in self.df.groupby(['student_class', 'subject']):
            scores = group['value'].dropna()
            n = len(scores)
            if n == 0 or subject not in self._dynamic_thresholds:
                continue
            d_g = self._dynamic_thresholds[subject]['d_g']
            d_e = self._dynamic_thresholds[subject]['d_e']
            pass_count = (scores >= 60).sum()
            excellence_count = (scores >= 85).sum()
            dg_count = (scores >= d_g).sum()
            de_count = (scores >= d_e).sum()
            results.append({
                'class': cls,
                'subject': subject,
                'count': n,
                'mean': round(scores.mean(), 2),
                'std': round(scores.std(), 2),
                'pass_rate': round(pass_count / n * 100, 2),
                'excellence_rate': round(excellence_count / n * 100, 2),
                'dg_rate': round(dg_count / n * 100, 2),
                'de_rate': round(de_count / n * 100, 2),
            })
        self._class_performance = pd.DataFrame(results)
        return self._class_performance

    def analyze_by_subject(self) -> pd.DataFrame:
        """Calculate statistics per subject (Mean, Max, Min, Std, Count, Median)."""
        stats = self.df.groupby('subject')['value'].agg(['count', 'mean', 'max', 'min', 'std', 'median'])
        stats['mean'] = stats['mean'].round(2)
        stats['std'] = stats['std'].round(2)
        return stats.reset_index()

    def get_subject_stats_df(self) -> pd.DataFrame:
        """Return subject statistics with Chinese column names."""
        stats = self.analyze_by_subject()
        return stats.rename(columns={
            'subject': '科目',
            'count': '人数',
            'mean': '平均分',
            'max': '最高分',
            'min': '最低分',
            'std': '标准差',
            'median': '中位数'
        })

    def get_text_summary(self) -> str:
        """Generate text summary of the analysis."""
        if self._dynamic_thresholds is None:
            self.calculate_dynamic_thresholds()
        if self._class_performance is None:
            self.calculate_class_performance()

        lines = []
        lines.append('数据摘要')
        total_students = self.df['student_id'].nunique()
        total_classes = self.df['student_class'].nunique()
        subjects = self.df['subject'].unique().tolist()
        lines.append(f'总学生数: {total_students}')
        lines.append(f'总班级数: {total_classes}')
        lines.append(f'科目: {" ".join(subjects)}')
        lines.append('')
        lines.append('动态阈值')
        for subj, thresh in self._dynamic_thresholds.items():
            lines.append(f'{subj}: D-G线={thresh["d_g"]}分, D-E线={thresh["d_e"]}分')
        lines.append('')
        lines.append('班级表现对比')
        if self._class_performance is not None and not self._class_performance.empty:
            for cls in sorted(self._class_performance['class'].unique()):
                summary_line = []
                for subject in subjects:
                    row = self._class_performance[
                        (self._class_performance['class'] == cls) &
                        (self._class_performance['subject'] == subject)
                    ]
                    if not row.empty:
                        row_data = row.iloc[0]
                        summary_line.append(
                            f'{subject}均分{row_data["mean"]:.1f}、'
                            f'及格率{row_data["pass_rate"]:.1f}%、'
                            f'D-G上线率{row_data["dg_rate"]:.1f}%'
                        )
                if summary_line:
                    lines.append(f'{cls}: {"; ".join(summary_line)}')
        return "\n".join(lines)

    def get_wide_format(self) -> pd.DataFrame:
        """Convert long format to wide format with Total_Score."""
        df = self.df.copy()
        
        if df.empty or 'value' not in df.columns:
            df['Total_Score'] = 0
            return df

        df['value'] = pd.to_numeric(df['value'], errors='coerce')
        
        logger.info(f"get_wide_format: Input df shape: {df.shape}, columns: {df.columns.tolist()}")
        
        index_cols = ['student_id', 'student_name', 'student_class']
        pivot_df = df.pivot_table(
            index=index_cols,
            columns='subject',
            values='value',
            aggfunc='first'
        ).reset_index()

        logger.info(f"get_wide_format: Pivot shape: {pivot_df.shape}, columns: {pivot_df.columns.tolist()}")
        
        subject_cols = [col for col in pivot_df.columns if col not in index_cols]
        
        logger.info(f"get_wide_format: Detected subject columns: {subject_cols}")
        
        if subject_cols:
            pivot_df['Total_Score'] = pivot_df[subject_cols].sum(axis=1, min_count=1)
            logger.info(f"get_wide_format: Total_Score stats - min: {pivot_df['Total_Score'].min()}, "
                       f"max: {pivot_df['Total_Score'].max()}, "
                       f"mean: {pivot_df['Total_Score'].mean()}")
        else:
            logger.warning("get_wide_format: No subject columns found after pivot!")
            pivot_df['Total_Score'] = 0
        
        return pivot_df

    def calculate_score_segments(self) -> pd.DataFrame:
        """
        Calculate score segment distribution for each subject.
        
        Returns:
            pd.DataFrame: Score segment distribution table with columns [科目, 60分以下, 60-79分, 80-89分, 90分及以上]
        """
        results = []

        for subject in self.df['subject'].unique():
            subject_scores = self.df[self.df['subject'] == subject]['value'].dropna()
            total = len(subject_scores)

            below_60 = (subject_scores < 60).sum()
            seg_60_79 = ((subject_scores >= 60) & (subject_scores < 80)).sum()
            seg_80_89 = ((subject_scores >= 80) & (subject_scores < 90)).sum()
            above_90 = (subject_scores >= 90).sum()

            results.append({
                '科目': subject,
                '60分以下': f"{below_60}人 ({below_60/total*100:.1f}%)",
                '60-79分': f"{seg_60_79}人 ({seg_60_79/total*100:.1f}%)",
                '80-89分': f"{seg_80_89}人 ({seg_80_89/total*100:.1f}%)",
                '90分及以上': f"{above_90}人 ({above_90/total*100:.1f}%)"
            })

        return pd.DataFrame(results)

    def get_top_students(self, top_n: int = 10) -> pd.DataFrame:
        """
        获取单科和总分的前N名学生

        Args:
            top_n: 返回前N名的学生数量，默认为10

        Returns:
            pd.DataFrame: 包含以下列的 DataFrame
            - 排名: 1 到 N
            - 科目: 科目名称（总分为'总分'）
            - 分数: 分数值
            - 学生ID: student_id
            - 姓名: student_name
            - 班级: student_class
            - 年级: student_grade
        """
        results = []

        for subject in self.df['subject'].unique():
            subject_df = self.df[self.df['subject'] == subject].copy()
            subject_top_n = subject_df.nlargest(top_n, 'value')

            for rank, (idx, row) in enumerate(subject_top_n.iterrows(), start=1):
                results.append({
                    '排名': rank,
                    '科目': subject,
                    '分数': round(row['value'], 2),
                    '学生ID': row['student_id'],
                    '姓名': row['student_name'],
                    '班级': row['student_class'],
                    '年级': row['student_grade']
                })

        wide_df = self.get_wide_format()
        if 'Total_Score' in wide_df.columns:
            # 从原始数据中获取每个学生的年级信息
            student_grades = self.df[['student_id', 'student_grade']].drop_duplicates('student_id')
            if not student_grades.empty:
                wide_df = wide_df.merge(
                    student_grades,
                    on='student_id',
                    how='left'
                )
            
            # 按总分降序排序，取前N名
            total_top_n = wide_df.nlargest(top_n, 'Total_Score')

            for rank, (idx, row) in enumerate(total_top_n.iterrows(), start=1):
                grade_val = row.get('student_grade', '')
                results.append({
                    '排名': rank,
                    '科目': '总分',
                    '分数': round(row['Total_Score'], 2),
                    '学生ID': row['student_id'],
                    '姓名': row['student_name'],
                    '班级': row['student_class'],
                    '年级': grade_val if pd.notna(grade_val) else '未知'
                })

        return pd.DataFrame(results)

    def get_top_students_df(self, top_n: int = 10) -> pd.DataFrame:
        """
        返回前N名学生 DataFrame（中文列名）

        Args:
            top_n: 返回前N名的学生数量，默认为10

        Returns:
            pd.DataFrame: 前N名学生排名表
        """
        top_df = self.get_top_students(top_n=top_n)
        if top_df.empty:
            return pd.DataFrame()

        return top_df[['排名', '科目', '分数', '姓名', '班级', '年级']].rename(columns={
            '排名': '排名',
            '科目': '科目',
            '分数': '分数',
            '学生ID': '学号',
            '姓名': '姓名',
            '班级': '班级',
            '年级': '年级'
        })


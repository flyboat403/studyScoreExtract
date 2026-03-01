import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.font_manager
import seaborn as sns
import os
import numpy as np
import pandas as pd
import logging

from ..core.config import settings

logger = logging.getLogger(__name__)

def apply_chinese_font(ax, font_prop=None, title=None, xlabel=None, ylabel=None):
    """Apply Chinese font to matplotlib text elements."""
    if font_prop is not None:
        if title:
            ax.set_title(title, fontproperties=font_prop)
        if xlabel:
            ax.set_xlabel(xlabel, fontproperties=font_prop)
        if ylabel:
            ax.set_ylabel(ylabel, fontproperties=font_prop)
    return ax

class ChartGenerator:
    def __init__(self, analyzer, output_dir=None, font_path=None):
        self.analyzer = analyzer
        self.output_dir = output_dir or os.path.join(settings.REPORT_DIR, 'charts')
        self.font_path = font_path or settings.CHINESE_FONT_PATH
        self.font_prop, font_found = self._setup_chinese_font(self.font_path)
        self.font_warning = not font_found
        self.max_mean = 100

        os.makedirs(self.output_dir, exist_ok=True)

    def _setup_chinese_font(self, font_path):
        """Setup Chinese font for matplotlib charts."""
        font_found = False
        font_prop = None

        try:
            if os.path.exists(font_path):
                font_prop = matplotlib.font_manager.FontProperties(fname=font_path)
                font_found = True
                logger.info(f'Using Chinese font: {font_path}')
            else:
                available_fonts = list(plt.rcParams['font.sans-serif'])
                chinese_fonts = ['SimHei', 'Microsoft YaHei', 'WenQuanYi Micro Hei', 'Noto Sans CJK SC', 'DejaVu Sans']
                for cf in chinese_fonts:
                    if cf in available_fonts:
                        plt.rcParams['font.sans-serif'] = [cf] + plt.rcParams['font.sans-serif']
                        plt.rcParams['axes.unicode_minus'] = False
                        font_found = True
                        logger.info(f'Using system Chinese font: {cf}')
                        break
                if not font_found:
                    logger.info(f'Available fonts: {available_fonts}')
        except Exception as e:
            logger.error(f'Error setting up Chinese font: {e}')

        if not font_found:
            logger.warning('No Chinese font found. Charts will display squares for Chinese text.')

        return font_prop, font_found

    def plot_score_distribution(self, save=True):
        fig, ax = plt.subplots(figsize=(14, 6))
        
        try:
            stats_df = self.analyzer.analyze_by_subject()
            
            if stats_df.empty:
                logger.warning("Score distribution plot: Stats DataFrame is empty")
                ax.text(0.5, 0.5, '无数据', ha='center', va='center', fontsize=14,
                        transform=ax.transAxes, fontproperties=self.font_prop)
            else:
                logger.info(f"Score distribution: {len(stats_df)} subjects")
                
                subjects = stats_df['subject'].tolist()
                x = np.arange(len(subjects))
                bar_width = 0.18
                
                means = stats_df['mean'].values
                maxes = stats_df['max'].values
                mins = stats_df['min'].values
                medians = stats_df['median'].values
                
                rects1 = ax.bar(x - 1.5 * bar_width, means, bar_width, label='平均分', color='#3498db', edgecolor='black', alpha=0.8)
                rects2 = ax.bar(x - 0.5 * bar_width, maxes, bar_width, label='最高分', color='#2ecc71', edgecolor='black', alpha=0.8)
                rects3 = ax.bar(x + 0.5 * bar_width, mins, bar_width, label='最低分', color='#e74c3c', edgecolor='black', alpha=0.8)
                rects4 = ax.bar(x + 1.5 * bar_width, medians, bar_width, label='中位数', color='#f39c12', edgecolor='black', alpha=0.8)
                
                ax.set_xlabel('科目', fontproperties=self.font_prop, fontsize=12)
                ax.set_ylabel('分数', fontproperties=self.font_prop, fontsize=12)
                ax.set_title('科目成绩对比分析 (平均/最高/最低/中位)', fontproperties=self.font_prop, fontsize=14, fontweight='bold')
                ax.set_xticks(x)
                ax.set_xticklabels(subjects, fontproperties=self.font_prop, rotation=45, ha='right')
                ax.legend(prop=self.font_prop, loc='upper right', bbox_to_anchor=(1.12, 1.05))
                ax.grid(True, alpha=0.3, axis='y')
                ax.set_ylim(0, max(100, maxes.max() * 1.1) if len(maxes) > 0 else 100)
                
                for rects in [rects1, rects2, rects3, rects4]:
                    for rect in rects:
                        height = rect.get_height()
                        if not np.isnan(height):
                            ax.text(rect.get_x() + rect.get_width()/2., height + 1,
                                    f'{height:.1f}',
                                    ha='center', va='bottom', fontsize=8)
                    
        except Exception as e:
            logger.error(f"Error creating score distribution plot: {e}", exc_info=True)
            ax.text(0.5, 0.5, f'图表生成失败:\n{str(e)}', ha='center', va='center',
                    fontsize=12, transform=ax.transAxes)
        
        path = os.path.join(self.output_dir, 'score_distribution.png')
        if save:
            plt.savefig(path, dpi=150, bbox_inches='tight', facecolor='white')
        plt.close()
        return path if save else fig

    def plot_class_comparison(self, save=True):
        fig, ax = plt.subplots(figsize=(12, 6))
        class_perf = self.analyzer.calculate_class_performance()
        subjects = class_perf['subject'].unique()
        classes = class_perf['class'].unique()
        x = np.arange(len(classes))
        width = 0.6 / len(subjects)
        for i, subj in enumerate(subjects):
            subj_data = class_perf[class_perf['subject'] == subj]
            means = subj_data.set_index('class').reindex(classes)['mean'].fillna(0)
            ax.bar(x + i * width, means, width, label=subj)
        ax.set_xlabel('班级', fontproperties=self.font_prop)
        ax.set_ylabel('平均分', fontproperties=self.font_prop)
        ax.set_title('各班级学科成绩对比', fontproperties=self.font_prop)
        ax.set_xticks(x + width * (len(subjects) - 1) / 2)
        ax.set_xticklabels(classes, fontproperties=self.font_prop, rotation=45)
        ax.legend(prop=self.font_prop)
        ax.grid(True, alpha=0.3)
        path = os.path.join(self.output_dir, 'class_comparison.png')
        if save:
            plt.savefig(path, dpi=150, bbox_inches='tight', facecolor='white')
        plt.close()
        return path if save else fig

    def plot_radar_chart(self, save=True):
        if not hasattr(self.analyzer, 'calculate_class_performance'):
            return None

        try:
            class_perf = self.analyzer.calculate_class_performance()
        except Exception as e:
            logger.error(f'Error getting class performance: {e}')
            return None

        if class_perf.empty:
            return None

        subjects = class_perf['subject'].unique()
        classes = class_perf['class'].unique()

        fig, ax = plt.subplots(figsize=(10, 10), subplot_kw=dict(projection='polar'))

        angles = np.linspace(0, 2 * np.pi, len(subjects), endpoint=False).tolist()
        angles += angles[:1]

        for cls in classes:
            values = []
            for subj in subjects:
                row = class_perf[(class_perf['class'] == cls) & (class_perf['subject'] == subj)]
                if not row.empty:
                    mean_value = row.iloc[0]['mean']
                    values.append(mean_value if pd.notna(mean_value) else 0)
                else:
                    values.append(0)
            values += values[:1]

            ax.plot(angles, values, 'o-', linewidth=2, label=cls)
            ax.fill(angles, values, alpha=0.15)

        ax.set_xticks(angles[:-1])
        ax.set_xticklabels(subjects, fontsize=10, fontproperties=self.font_prop)
        ax.set_ylim(0, max(self.max_mean, max(values[:-1])) * 1.1)
        ax.set_yticks([20, 40, 60, 80, 100])
        ax.set_yticklabels([str(x) for x in [20, 40, 60, 80, 100]], fontsize=8, fontproperties=self.font_prop)
        ax.grid(True, linestyle='--', alpha=0.6)
        ax.legend(loc='upper right', bbox_to_anchor=(1.3, 1.1), fontsize=9, prop=self.font_prop)
        ax.set_title('各班级学科成绩雷达图', pad=20, fontsize=14, fontweight='bold', fontproperties=self.font_prop)

        plt.tight_layout()
        path = os.path.join(self.output_dir, 'radar_chart.png')
        if save:
            plt.savefig(path, dpi=150, bbox_inches='tight', facecolor='white')
            plt.close()
        return path if save else fig

    def generate_all(self):
        paths = {}
        try:
            paths['distribution'] = self.plot_score_distribution()
        except Exception as e:
            logger.error(f'Error creating distribution plot: {e}')
        try:
            paths['comparison'] = self.plot_class_comparison()
        except Exception as e:
            logger.error(f'Error creating comparison plot: {e}')
        try:
            radar_path = self.plot_radar_chart()
            if radar_path:
                paths['radar'] = radar_path
        except Exception as e:
            logger.error(f'Error creating radar plot: {e}')
        return paths, self.font_warning

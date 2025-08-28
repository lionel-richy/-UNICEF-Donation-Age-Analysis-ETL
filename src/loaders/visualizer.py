"""
Data visualizer for age-donation relationship analysis.

This module creates comprehensive visualizations and dashboards
to analyze the relationship between population age and donation patterns.
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import seaborn as sns
from plotly.subplots import make_subplots

from config.settings import get_settings
from src.utils.logger import LoggerMixin, get_logger
from src.utils.helpers import format_currency, create_output_filename

logger = get_logger(__name__)


class Visualizer(LoggerMixin):
    """
    Comprehensive visualizer for age-donation relationship analysis.
    
    This class creates various types of visualizations including
    charts, dashboards, and interactive plots to analyze donation
    patterns across different age groups and regions.
    """
    
    def __init__(self, output_dir: Optional[Path] = None):
        """
        Initialize the visualizer.
        
        Args:
            output_dir: Directory for saving visualizations
        """
        self.settings = get_settings()
        self.output_dir = output_dir or self.settings.output_dir
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # Set up plotting style
        self._setup_plotting_style()
        
        self.logger.info(f"Initialized visualizer with output directory: {self.output_dir}")
    
    def _setup_plotting_style(self):
        """Set up consistent plotting style for all visualizations."""
        # Set seaborn style
        sns.set_style("whitegrid")
        sns.set_palette("husl")
        
        # Set matplotlib style
        plt.style.use('seaborn-v0_8')
        
        # Set figure parameters
        plt.rcParams['figure.figsize'] = (12, 8)
        plt.rcParams['figure.dpi'] = self.settings.figure_dpi
        plt.rcParams['font.size'] = 12
        plt.rcParams['axes.titlesize'] = 14
        plt.rcParams['axes.labelsize'] = 12
    
    def create_age_donation_analysis(self, data: pd.DataFrame) -> Dict[str, str]:
        """
        Create comprehensive age-donation relationship analysis.
        
        Args:
            data: Combined dataset with age and donation information
            
        Returns:
            Dict[str, str]: Dictionary containing paths to generated visualizations
        """
        self.logger.info("Creating comprehensive age-donation analysis")
        
        try:
            results = {}
            
            # 1. Age group donation analysis
            results['age_group_analysis'] = self._create_age_group_analysis(data)
            
            # 2. Regional donation patterns
            results['regional_analysis'] = self._create_regional_analysis(data)
            
            # 3. Age distribution vs donation correlation
            results['correlation_analysis'] = self._create_correlation_analysis(data)
            
            # 4. Interactive dashboard
            results['interactive_dashboard'] = self._create_interactive_dashboard(data)
            
            # 5. Summary statistics report
            results['summary_report'] = self._create_summary_report(data)
            
            self.logger.info("Successfully created all visualizations")
            return results
            
        except Exception as e:
            self.logger.error(f"Failed to create age-donation analysis: {e}")
            raise
    
    def _create_age_group_analysis(self, data: pd.DataFrame) -> str:
        """
        Create age group donation analysis visualizations.
        
        Args:
            data: Combined dataset
            
        Returns:
            str: Path to saved visualization
        """
        self.logger.info("Creating age group analysis")
        
        # Create subplots
        fig, axes = plt.subplots(2, 2, figsize=(16, 12))
        fig.suptitle('Age Group Donation Analysis', fontsize=16, fontweight='bold')
        
        # 1. Average donation amount by age group
        if 'donor_age_group' in data.columns and 'avg_donation_amount' in data.columns:
            age_donation = data.groupby('donor_age_group')['avg_donation_amount'].mean().sort_values(ascending=False)
            
            axes[0, 0].bar(age_donation.index, age_donation.values, color='skyblue', alpha=0.7)
            axes[0, 0].set_title('Average Donation Amount by Age Group')
            axes[0, 0].set_xlabel('Age Group')
            axes[0, 0].set_ylabel('Average Donation Amount (€)')
            axes[0, 0].tick_params(axis='x', rotation=45)
            
            # Add value labels on bars
            for i, v in enumerate(age_donation.values):
                axes[0, 0].text(i, v + max(age_donation.values) * 0.01, 
                              f'€{v:.0f}', ha='center', va='bottom')
        
        # 2. Total donations by age group
        if 'donor_age_group' in data.columns and 'total_donations' in data.columns:
            age_total = data.groupby('donor_age_group')['total_donations'].sum().sort_values(ascending=False)
            
            axes[0, 1].pie(age_total.values, labels=age_total.index, autopct='%1.1f%%', startangle=90)
            axes[0, 1].set_title('Total Donations by Age Group')
        
        # 3. Donor count by age group
        if 'donor_age_group' in data.columns and 'unique_donors' in data.columns:
            age_donors = data.groupby('donor_age_group')['unique_donors'].sum().sort_values(ascending=False)
            
            axes[1, 0].bar(age_donors.index, age_donors.values, color='lightgreen', alpha=0.7)
            axes[1, 0].set_title('Number of Donors by Age Group')
            axes[1, 0].set_xlabel('Age Group')
            axes[1, 0].set_ylabel('Number of Donors')
            axes[1, 0].tick_params(axis='x', rotation=45)
        
        # 4. Donations per donor by age group
        if 'donor_age_group' in data.columns and 'donations_per_donor' in data.columns:
            age_efficiency = data.groupby('donor_age_group')['donations_per_donor'].mean().sort_values(ascending=False)
            
            axes[1, 1].bar(age_efficiency.index, age_efficiency.values, color='orange', alpha=0.7)
            axes[1, 1].set_title('Average Donations per Donor by Age Group')
            axes[1, 1].set_xlabel('Age Group')
            axes[1, 1].set_ylabel('Donations per Donor')
            axes[1, 1].tick_params(axis='x', rotation=45)
        
        plt.tight_layout()
        
        # Save the plot
        filename = create_output_filename('age_group_analysis', extension='png')
        filepath = self.output_dir / filename
        plt.savefig(filepath, dpi=300, bbox_inches='tight')
        plt.close()
        
        self.logger.info(f"Saved age group analysis to: {filepath}")
        return str(filepath)
    
    def _create_regional_analysis(self, data: pd.DataFrame) -> str:
        """
        Create regional donation analysis visualizations.
        
        Args:
            data: Combined dataset
            
        Returns:
            str: Path to saved visualization
        """
        self.logger.info("Creating regional analysis")
        
        # Create subplots
        fig, axes = plt.subplots(2, 2, figsize=(16, 12))
        fig.suptitle('Regional Donation Analysis', fontsize=16, fontweight='bold')
        
        # 1. Top regions by total donation amount
        if 'region_name' in data.columns and 'total_donation_amount' in data.columns:
            top_regions = data.groupby('region_name')['total_donation_amount'].sum().sort_values(ascending=False).head(10)
            
            axes[0, 0].barh(range(len(top_regions)), top_regions.values, color='coral', alpha=0.7)
            axes[0, 0].set_yticks(range(len(top_regions)))
            axes[0, 0].set_yticklabels(top_regions.index)
            axes[0, 0].set_title('Top 10 Regions by Total Donation Amount')
            axes[0, 0].set_xlabel('Total Donation Amount (€)')
        
        # 2. Donation per capita by region type
        if 'region_type' in data.columns and 'donation_per_capita' in data.columns:
            region_per_capita = data.groupby('region_type')['donation_per_capita'].mean().sort_values(ascending=False)
            
            axes[0, 1].bar(region_per_capita.index, region_per_capita.values, color='lightblue', alpha=0.7)
            axes[0, 1].set_title('Average Donation per Capita by Region Type')
            axes[0, 1].set_xlabel('Region Type')
            axes[0, 1].set_ylabel('Donation per Capita (€)')
            axes[0, 1].tick_params(axis='x', rotation=45)
        
        # 3. Scatter plot: Population vs Total Donations
        if 'total_population' in data.columns and 'total_donation_amount' in data.columns:
            axes[1, 0].scatter(data['total_population'], data['total_donation_amount'], 
                             alpha=0.6, color='purple')
            axes[1, 0].set_title('Population vs Total Donations')
            axes[1, 0].set_xlabel('Population')
            axes[1, 0].set_ylabel('Total Donation Amount (€)')
            
            # Add trend line
            z = np.polyfit(data['total_population'].dropna(), 
                          data['total_donation_amount'].dropna(), 1)
            p = np.poly1d(z)
            axes[1, 0].plot(data['total_population'], p(data['total_population']), 
                           "r--", alpha=0.8)
        
        # 4. Region type distribution
        if 'region_type' in data.columns:
            region_counts = data['region_type'].value_counts()
            
            axes[1, 1].pie(region_counts.values, labels=region_counts.index, autopct='%1.1f%%', startangle=90)
            axes[1, 1].set_title('Distribution of Region Types')
        
        plt.tight_layout()
        
        # Save the plot
        filename = create_output_filename('regional_analysis', extension='png')
        filepath = self.output_dir / filename
        plt.savefig(filepath, dpi=300, bbox_inches='tight')
        plt.close()
        
        self.logger.info(f"Saved regional analysis to: {filepath}")
        return str(filepath)
    
    def _create_correlation_analysis(self, data: pd.DataFrame) -> str:
        """
        Create correlation analysis between age distribution and donations.
        
        Args:
            data: Combined dataset
            
        Returns:
            str: Path to saved visualization
        """
        self.logger.info("Creating correlation analysis")
        
        # Create subplots
        fig, axes = plt.subplots(2, 2, figsize=(16, 12))
        fig.suptitle('Age Distribution vs Donation Correlation Analysis', fontsize=16, fontweight='bold')
        
        # Get age group percentage columns
        age_pct_columns = [col for col in data.columns if col.startswith('pct_')]
        
        if age_pct_columns and 'donation_per_capita' in data.columns:
            # 1. Correlation heatmap
            correlation_data = data[age_pct_columns + ['donation_per_capita']].corr()
            
            sns.heatmap(correlation_data, annot=True, cmap='coolwarm', center=0, 
                       ax=axes[0, 0], fmt='.2f')
            axes[0, 0].set_title('Correlation Heatmap: Age Groups vs Donation per Capita')
        
        # 2. Scatter plot: Young population vs donation per capita
        if 'pct_18_24' in data.columns and 'donation_per_capita' in data.columns:
            axes[0, 1].scatter(data['pct_18_24'], data['donation_per_capita'], alpha=0.6, color='blue')
            axes[0, 1].set_title('Young Population (18-24) vs Donation per Capita')
            axes[0, 1].set_xlabel('Percentage of Population 18-24')
            axes[0, 1].set_ylabel('Donation per Capita (€)')
            
            # Add trend line
            z = np.polyfit(data['pct_18_24'].dropna(), data['donation_per_capita'].dropna(), 1)
            p = np.poly1d(z)
            axes[0, 1].plot(data['pct_18_24'], p(data['pct_18_24']), "r--", alpha=0.8)
        
        # 3. Scatter plot: Elderly population vs donation per capita
        if 'pct_65_74' in data.columns and 'donation_per_capita' in data.columns:
            axes[1, 0].scatter(data['pct_65_74'], data['donation_per_capita'], alpha=0.6, color='green')
            axes[1, 0].set_title('Elderly Population (65-74) vs Donation per Capita')
            axes[1, 0].set_xlabel('Percentage of Population 65-74')
            axes[1, 0].set_ylabel('Donation per Capita (€)')
            
            # Add trend line
            z = np.polyfit(data['pct_65_74'].dropna(), data['donation_per_capita'].dropna(), 1)
            p = np.poly1d(z)
            axes[1, 0].plot(data['pct_65_74'], p(data['pct_65_74']), "r--", alpha=0.8)
        
        # 4. Box plot: Donation per capita by region type
        if 'region_type' in data.columns and 'donation_per_capita' in data.columns:
            data.boxplot(column='donation_per_capita', by='region_type', ax=axes[1, 1])
            axes[1, 1].set_title('Donation per Capita by Region Type')
            axes[1, 1].set_xlabel('Region Type')
            axes[1, 1].set_ylabel('Donation per Capita (€)')
        
        plt.tight_layout()
        
        # Save the plot
        filename = create_output_filename('correlation_analysis', extension='png')
        filepath = self.output_dir / filename
        plt.savefig(filepath, dpi=300, bbox_inches='tight')
        plt.close()
        
        self.logger.info(f"Saved correlation analysis to: {filepath}")
        return str(filepath)
    
    def _create_interactive_dashboard(self, data: pd.DataFrame) -> str:
        """
        Create an interactive Plotly dashboard.
        
        Args:
            data: Combined dataset
            
        Returns:
            str: Path to saved HTML dashboard
        """
        self.logger.info("Creating interactive dashboard")
        
        # Create subplots
        fig = make_subplots(
            rows=2, cols=2,
            subplot_titles=(
                'Donation Amount by Age Group',
                'Regional Donation Distribution',
                'Age vs Donation Correlation',
                'Donation per Capita by Region Type'
            ),
            specs=[[{"type": "bar"}, {"type": "scatter"}],
                   [{"type": "scatter"}, {"type": "box"}]]
        )
        
        # 1. Bar chart: Average donation by age group
        if 'donor_age_group' in data.columns and 'avg_donation_amount' in data.columns:
            age_donation = data.groupby('donor_age_group')['avg_donation_amount'].mean().sort_values(ascending=False)
            
            fig.add_trace(
                go.Bar(x=age_donation.index, y=age_donation.values, name='Avg Donation'),
                row=1, col=1
            )
        
        # 2. Scatter plot: Population vs Total Donations
        if 'total_population' in data.columns and 'total_donation_amount' in data.columns:
            fig.add_trace(
                go.Scatter(
                    x=data['total_population'],
                    y=data['total_donation_amount'],
                    mode='markers',
                    name='Population vs Donations',
                    text=data.get('region_name', ''),
                    hovertemplate='<b>%{text}</b><br>Population: %{x:,.0f}<br>Donations: €%{y:,.0f}<extra></extra>'
                ),
                row=1, col=2
            )
        
        # 3. Scatter plot: Age group vs donation per capita
        if 'pct_25_34' in data.columns and 'donation_per_capita' in data.columns:
            fig.add_trace(
                go.Scatter(
                    x=data['pct_25_34'],
                    y=data['donation_per_capita'],
                    mode='markers',
                    name='Age 25-34 vs Donation',
                    text=data.get('region_name', ''),
                    hovertemplate='<b>%{text}</b><br>Age 25-34: %{x:.1f}%<br>Donation per Capita: €%{y:.2f}<extra></extra>'
                ),
                row=2, col=1
            )
        
        # 4. Box plot: Donation per capita by region type
        if 'region_type' in data.columns and 'donation_per_capita' in data.columns:
            for region_type in data['region_type'].unique():
                region_data = data[data['region_type'] == region_type]['donation_per_capita']
                fig.add_trace(
                    go.Box(y=region_data, name=region_type),
                    row=2, col=2
                )
        
        # Update layout
        fig.update_layout(
            title_text="Interactive Age-Donation Analysis Dashboard",
            showlegend=False,
            height=800
        )
        
        # Save the dashboard
        filename = create_output_filename('interactive_dashboard', extension='html')
        filepath = self.output_dir / filename
        fig.write_html(str(filepath))
        
        self.logger.info(f"Saved interactive dashboard to: {filepath}")
        return str(filepath)
    
    def _create_summary_report(self, data: pd.DataFrame) -> str:
        """
        Create a comprehensive summary report with statistics.
        
        Args:
            data: Combined dataset
            
        Returns:
            str: Path to saved report
        """
        self.logger.info("Creating summary report")
        
        # Calculate summary statistics
        summary_stats = self._calculate_summary_statistics(data)
        
        # Create report content
        report_content = self._generate_report_content(summary_stats, data)
        
        # Save report
        filename = create_output_filename('summary_report', extension='html')
        filepath = self.output_dir / filename
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(report_content)
        
        self.logger.info(f"Saved summary report to: {filepath}")
        return str(filepath)
    
    def _calculate_summary_statistics(self, data: pd.DataFrame) -> Dict[str, any]:
        """
        Calculate comprehensive summary statistics.
        
        Args:
            data: Combined dataset
            
        Returns:
            Dict[str, any]: Summary statistics
        """
        stats = {
            'total_records': len(data),
            'total_regions': data.get('kgs_standardized', pd.Series()).nunique(),
            'total_donation_amount': data.get('total_donation_amount', pd.Series()).sum(),
            'total_donations': data.get('total_donations', pd.Series()).sum(),
            'unique_donors': data.get('unique_donors', pd.Series()).sum(),
            'total_population': data.get('total_population', pd.Series()).sum(),
            'avg_donation_amount': data.get('avg_donation_amount', pd.Series()).mean(),
            'avg_donation_per_capita': data.get('donation_per_capita', pd.Series()).mean(),
        }
        
        # Age group statistics
        if 'donor_age_group' in data.columns:
            stats['age_group_distribution'] = data['donor_age_group'].value_counts().to_dict()
        
        # Region type statistics
        if 'region_type' in data.columns:
            stats['region_type_distribution'] = data['region_type'].value_counts().to_dict()
        
        # Top performing regions
        if 'region_name' in data.columns and 'total_donation_amount' in data.columns:
            stats['top_regions'] = data.groupby('region_name')['total_donation_amount'].sum().sort_values(ascending=False).head(5).to_dict()
        
        return stats
    
    def _generate_report_content(self, stats: Dict[str, any], data: pd.DataFrame) -> str:
        """
        Generate HTML report content.
        
        Args:
            stats: Summary statistics
            data: Combined dataset
            
        Returns:
            str: HTML report content
        """
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>UNICEF Age-Donation Analysis Report</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 40px; }}
                .header {{ background-color: #0066cc; color: white; padding: 20px; text-align: center; }}
                .section {{ margin: 20px 0; padding: 20px; border: 1px solid #ddd; border-radius: 5px; }}
                .stat {{ display: inline-block; margin: 10px; padding: 15px; background-color: #f5f5f5; border-radius: 5px; }}
                .stat-value {{ font-size: 24px; font-weight: bold; color: #0066cc; }}
                .stat-label {{ font-size: 14px; color: #666; }}
                table {{ width: 100%; border-collapse: collapse; margin: 10px 0; }}
                th, td {{ padding: 8px; text-align: left; border-bottom: 1px solid #ddd; }}
                th {{ background-color: #f2f2f2; }}
            </style>
        </head>
        <body>
            <div class="header">
                <h1>UNICEF Age-Donation Analysis Report</h1>
                <p>Generated on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
            </div>
            
            <div class="section">
                <h2>Executive Summary</h2>
                <div class="stat">
                    <div class="stat-value">{format_currency(stats['total_donation_amount'])}</div>
                    <div class="stat-label">Total Donation Amount</div>
                </div>
                <div class="stat">
                    <div class="stat-value">{stats['total_donations']:,}</div>
                    <div class="stat-label">Total Donations</div>
                </div>
                <div class="stat">
                    <div class="stat-value">{stats['unique_donors']:,}</div>
                    <div class="stat-label">Unique Donors</div>
                </div>
                <div class="stat">
                    <div class="stat-value">{stats['total_regions']:,}</div>
                    <div class="stat-label">Regions Analyzed</div>
                </div>
            </div>
            
            <div class="section">
                <h2>Key Findings</h2>
                <ul>
                    <li>Average donation amount: {format_currency(stats['avg_donation_amount'])}</li>
                    <li>Average donation per capita: {format_currency(stats['avg_donation_per_capita'])}</li>
                    <li>Total population covered: {stats['total_population']:,}</li>
                </ul>
            </div>
        """
        
        # Add age group distribution if available
        if 'age_group_distribution' in stats:
            html_content += """
            <div class="section">
                <h2>Donor Age Group Distribution</h2>
                <table>
                    <tr><th>Age Group</th><th>Number of Donors</th><th>Percentage</th></tr>
            """
            
            total_donors = sum(stats['age_group_distribution'].values())
            for age_group, count in stats['age_group_distribution'].items():
                percentage = (count / total_donors) * 100
                html_content += f"<tr><td>{age_group}</td><td>{count:,}</td><td>{percentage:.1f}%</td></tr>"
            
            html_content += "</table></div>"
        
        # Add top regions if available
        if 'top_regions' in stats:
            html_content += """
            <div class="section">
                <h2>Top 5 Regions by Total Donation Amount</h2>
                <table>
                    <tr><th>Region</th><th>Total Donation Amount</th></tr>
            """
            
            for region, amount in stats['top_regions'].items():
                html_content += f"<tr><td>{region}</td><td>{format_currency(amount)}</td></tr>"
            
            html_content += "</table></div>"
        
        html_content += """
            <div class="section">
                <h2>Methodology</h2>
                <p>This analysis combines donation data from UNICEF's transactional database with population data from the German Federal Statistical Office (DESTATIS) using postal code to KGS (Kreisgemeindeschlüssel) mapping.</p>
                <p>The analysis examines the relationship between population age distribution and donation patterns across different regions in Germany.</p>
            </div>
        </body>
        </html>
        """
        
        return html_content
    
    def create_simple_chart(self, data: pd.DataFrame, chart_type: str, x_col: str, y_col: str, 
                           title: str = None) -> str:
        """
        Create a simple chart of specified type.
        
        Args:
            data: Dataset to visualize
            chart_type: Type of chart ('bar', 'line', 'scatter', 'pie')
            x_col: Column name for x-axis
            y_col: Column name for y-axis
            title: Chart title
            
        Returns:
            str: Path to saved chart
        """
        self.logger.info(f"Creating {chart_type} chart: {x_col} vs {y_col}")
        
        fig, ax = plt.subplots(figsize=(10, 6))
        
        if chart_type == 'bar':
            data.plot(kind='bar', x=x_col, y=y_col, ax=ax)
        elif chart_type == 'line':
            data.plot(kind='line', x=x_col, y=y_col, ax=ax)
        elif chart_type == 'scatter':
            data.plot(kind='scatter', x=x_col, y=y_col, ax=ax)
        elif chart_type == 'pie':
            data.plot(kind='pie', y=y_col, labels=data[x_col], ax=ax)
        else:
            raise ValueError(f"Unsupported chart type: {chart_type}")
        
        if title:
            ax.set_title(title)
        
        plt.tight_layout()
        
        # Save the chart
        filename = create_output_filename(f'{chart_type}_chart_{x_col}_{y_col}', extension='png')
        filepath = self.output_dir / filename
        plt.savefig(filepath, dpi=300, bbox_inches='tight')
        plt.close()
        
        self.logger.info(f"Saved {chart_type} chart to: {filepath}")
        return str(filepath)

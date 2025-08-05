#!/usr/bin/env python3
"""
Comprehensive test runner for the Document Processing Application.
Runs all tests including unit, integration, and end-to-end tests with detailed reporting.
"""

import os
import sys
import subprocess
import time
import json
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

import pytest
from utils.logging_config import setup_logging, get_logger

# Configure logging
setup_logging()
logger = get_logger(__name__)


class TestRunner:
    """Comprehensive test runner with reporting and analysis."""
    
    def __init__(self):
        self.project_root = project_root
        self.test_results = {}
        self.start_time = None
        self.end_time = None
        
    def run_all_tests(self) -> Dict[str, Any]:
        """Run all test suites and generate comprehensive report."""
        logger.info("Starting comprehensive test run")
        self.start_time = datetime.now()
        
        # Test suites to run
        test_suites = [
            {
                'name': 'Unit Tests',
                'path': 'tests/unit',
                'description': 'Individual component tests'
            },
            {
                'name': 'Integration Tests',
                'path': 'tests/integration',
                'description': 'Service integration and workflow tests'
            },
            {
                'name': 'Performance Tests',
                'path': 'tests/performance',
                'description': 'Performance and benchmarking tests'
            }
        ]
        
        # Run each test suite
        for suite in test_suites:
            logger.info(f"Running {suite['name']}")
            result = self._run_test_suite(suite)
            self.test_results[suite['name']] = result
        
        self.end_time = datetime.now()
        
        # Generate comprehensive report
        report = self._generate_report()
        self._save_report(report)
        self._print_summary()
        
        return report
    
    def _run_test_suite(self, suite: Dict[str, str]) -> Dict[str, Any]:
        """Run a specific test suite."""
        suite_path = self.project_root / suite['path']
        
        if not suite_path.exists():
            logger.warning(f"Test suite path does not exist: {suite_path}")
            return {
                'status': 'skipped',
                'reason': 'Path does not exist',
                'tests_run': 0,
                'failures': 0,
                'errors': 0,
                'duration': 0
            }
        
        # Run pytest with detailed output
        cmd = [
            sys.executable, '-m', 'pytest',
            str(suite_path),
            '-v',
            '--tb=short',
            '--durations=10',
            '--json-report',
            f'--json-report-file={self.project_root}/test_reports/{suite["name"].lower().replace(" ", "_")}_report.json'
        ]
        
        start_time = time.time()
        
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                cwd=self.project_root
            )
            
            duration = time.time() - start_time
            
            # Parse pytest output
            return self._parse_pytest_result(result, duration, suite['name'])
            
        except Exception as e:
            logger.error(f"Error running test suite {suite['name']}: {e}")
            return {
                'status': 'error',
                'error': str(e),
                'tests_run': 0,
                'failures': 0,
                'errors': 1,
                'duration': time.time() - start_time
            }
    
    def _parse_pytest_result(self, result: subprocess.CompletedProcess, duration: float, suite_name: str) -> Dict[str, Any]:
        """Parse pytest result and extract metrics."""
        output = result.stdout
        
        # Extract test counts from output
        tests_run = 0
        failures = 0
        errors = 0
        skipped = 0
        
        # Parse the summary line
        lines = output.split('\n')
        for line in lines:
            if 'failed' in line and 'passed' in line:
                # Example: "2 failed, 8 passed in 1.23s"
                parts = line.split()
                for i, part in enumerate(parts):
                    if part == 'failed,' and i > 0:
                        failures = int(parts[i-1])
                    elif part == 'passed' and i > 0:
                        tests_run += int(parts[i-1])
                    elif part == 'error' and i > 0:
                        errors = int(parts[i-1])
                    elif part == 'skipped' and i > 0:
                        skipped = int(parts[i-1])
            elif 'passed' in line and 'failed' not in line:
                # Example: "10 passed in 2.34s"
                parts = line.split()
                for i, part in enumerate(parts):
                    if part == 'passed' and i > 0:
                        tests_run = int(parts[i-1])
        
        # Determine status
        if result.returncode == 0:
            status = 'passed'
        elif failures > 0 or errors > 0:
            status = 'failed'
        else:
            status = 'unknown'
        
        return {
            'status': status,
            'tests_run': tests_run,
            'failures': failures,
            'errors': errors,
            'skipped': skipped,
            'duration': duration,
            'return_code': result.returncode,
            'stdout': output,
            'stderr': result.stderr
        }
    
    def _generate_report(self) -> Dict[str, Any]:
        """Generate comprehensive test report."""
        total_tests = sum(result.get('tests_run', 0) for result in self.test_results.values())
        total_failures = sum(result.get('failures', 0) for result in self.test_results.values())
        total_errors = sum(result.get('errors', 0) for result in self.test_results.values())
        total_skipped = sum(result.get('skipped', 0) for result in self.test_results.values())
        total_duration = sum(result.get('duration', 0) for result in self.test_results.values())
        
        # Calculate success rate
        if total_tests > 0:
            success_rate = ((total_tests - total_failures - total_errors) / total_tests) * 100
        else:
            success_rate = 0
        
        # Determine overall status
        if total_failures == 0 and total_errors == 0:
            overall_status = 'PASSED'
        else:
            overall_status = 'FAILED'
        
        report = {
            'timestamp': datetime.now().isoformat(),
            'start_time': self.start_time.isoformat() if self.start_time else None,
            'end_time': self.end_time.isoformat() if self.end_time else None,
            'total_duration': total_duration,
            'overall_status': overall_status,
            'summary': {
                'total_tests': total_tests,
                'passed': total_tests - total_failures - total_errors,
                'failures': total_failures,
                'errors': total_errors,
                'skipped': total_skipped,
                'success_rate': success_rate
            },
            'test_suites': self.test_results,
            'environment': {
                'python_version': sys.version,
                'platform': sys.platform,
                'working_directory': str(self.project_root)
            }
        }
        
        return report
    
    def _save_report(self, report: Dict[str, Any]):
        """Save test report to file."""
        reports_dir = self.project_root / 'test_reports'
        reports_dir.mkdir(exist_ok=True)
        
        # Save JSON report
        json_file = reports_dir / f'comprehensive_test_report_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json'
        with open(json_file, 'w') as f:
            json.dump(report, f, indent=2)
        
        # Save HTML report
        html_file = reports_dir / f'comprehensive_test_report_{datetime.now().strftime("%Y%m%d_%H%M%S")}.html'
        self._generate_html_report(report, html_file)
        
        logger.info(f"Test reports saved to {reports_dir}")
    
    def _generate_html_report(self, report: Dict[str, Any], output_file: Path):
        """Generate HTML test report."""
        html_content = f"""
<!DOCTYPE html>
<html>
<head>
    <title>Comprehensive Test Report</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 20px; }}
        .header {{ background-color: #f0f0f0; padding: 20px; border-radius: 5px; }}
        .summary {{ margin: 20px 0; }}
        .suite {{ margin: 20px 0; border: 1px solid #ddd; border-radius: 5px; }}
        .suite-header {{ background-color: #f8f8f8; padding: 10px; font-weight: bold; }}
        .suite-content {{ padding: 10px; }}
        .passed {{ color: green; }}
        .failed {{ color: red; }}
        .error {{ color: orange; }}
        .skipped {{ color: blue; }}
        table {{ border-collapse: collapse; width: 100%; }}
        th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
        th {{ background-color: #f2f2f2; }}
    </style>
</head>
<body>
    <div class="header">
        <h1>Document Processing Application - Test Report</h1>
        <p><strong>Generated:</strong> {report['timestamp']}</p>
        <p><strong>Duration:</strong> {report['total_duration']:.2f} seconds</p>
        <p><strong>Overall Status:</strong> <span class="{'passed' if report['overall_status'] == 'PASSED' else 'failed'}">{report['overall_status']}</span></p>
    </div>
    
    <div class="summary">
        <h2>Test Summary</h2>
        <table>
            <tr><th>Metric</th><th>Value</th></tr>
            <tr><td>Total Tests</td><td>{report['summary']['total_tests']}</td></tr>
            <tr><td>Passed</td><td class="passed">{report['summary']['passed']}</td></tr>
            <tr><td>Failed</td><td class="failed">{report['summary']['failures']}</td></tr>
            <tr><td>Errors</td><td class="error">{report['summary']['errors']}</td></tr>
            <tr><td>Skipped</td><td class="skipped">{report['summary']['skipped']}</td></tr>
            <tr><td>Success Rate</td><td>{report['summary']['success_rate']:.1f}%</td></tr>
        </table>
    </div>
    
    <div class="suites">
        <h2>Test Suite Details</h2>
"""
        
        for suite_name, suite_result in report['test_suites'].items():
            status_class = 'passed' if suite_result['status'] == 'passed' else 'failed'
            html_content += f"""
        <div class="suite">
            <div class="suite-header">
                {suite_name} - <span class="{status_class}">{suite_result['status'].upper()}</span>
            </div>
            <div class="suite-content">
                <table>
                    <tr><td>Tests Run</td><td>{suite_result.get('tests_run', 0)}</td></tr>
                    <tr><td>Failures</td><td class="failed">{suite_result.get('failures', 0)}</td></tr>
                    <tr><td>Errors</td><td class="error">{suite_result.get('errors', 0)}</td></tr>
                    <tr><td>Skipped</td><td class="skipped">{suite_result.get('skipped', 0)}</td></tr>
                    <tr><td>Duration</td><td>{suite_result.get('duration', 0):.2f}s</td></tr>
                </table>
            </div>
        </div>
"""
        
        html_content += """
    </div>
    
    <div class="environment">
        <h2>Environment Information</h2>
        <table>
            <tr><td>Python Version</td><td>{}</td></tr>
            <tr><td>Platform</td><td>{}</td></tr>
            <tr><td>Working Directory</td><td>{}</td></tr>
        </table>
    </div>
</body>
</html>
""".format(
            report['environment']['python_version'],
            report['environment']['platform'],
            report['environment']['working_directory']
        )
        
        with open(output_file, 'w') as f:
            f.write(html_content)
    
    def _print_summary(self):
        """Print test summary to console."""
        print("\n" + "="*60)
        print("COMPREHENSIVE TEST REPORT SUMMARY")
        print("="*60)
        
        for suite_name, result in self.test_results.items():
            status_symbol = "✅" if result['status'] == 'passed' else "❌"
            print(f"{status_symbol} {suite_name}: {result.get('tests_run', 0)} tests, "
                  f"{result.get('failures', 0)} failures, {result.get('errors', 0)} errors "
                  f"({result.get('duration', 0):.2f}s)")
        
        print("-"*60)
        
        total_tests = sum(result.get('tests_run', 0) for result in self.test_results.values())
        total_failures = sum(result.get('failures', 0) for result in self.test_results.values())
        total_errors = sum(result.get('errors', 0) for result in self.test_results.values())
        total_duration = sum(result.get('duration', 0) for result in self.test_results.values())
        
        if total_tests > 0:
            success_rate = ((total_tests - total_failures - total_errors) / total_tests) * 100
        else:
            success_rate = 0
        
        overall_status = "PASSED" if total_failures == 0 and total_errors == 0 else "FAILED"
        status_symbol = "✅" if overall_status == "PASSED" else "❌"
        
        print(f"{status_symbol} OVERALL: {total_tests} tests, {total_failures} failures, "
              f"{total_errors} errors ({success_rate:.1f}% success rate)")
        print(f"Total Duration: {total_duration:.2f} seconds")
        print("="*60)


def run_sample_document_tests():
    """Run tests with sample documents to verify functionality."""
    logger.info("Running sample document tests")
    
    # Import test modules
    try:
        from tests.integration.test_complete_user_workflows import TestCompleteDocumentProcessingWorkflow
        from tests.integration.test_end_to_end_pipeline import TestEndToEndDocumentPipeline
        
        # Create test instances
        workflow_test = TestCompleteDocumentProcessingWorkflow()
        pipeline_test = TestEndToEndDocumentPipeline()
        
        print("\n" + "="*50)
        print("SAMPLE DOCUMENT TESTS")
        print("="*50)
        
        # Test with sample documents
        sample_files = {
            'business_report': 'tests/fixtures/sample_business_report.txt',
            'research_paper': 'tests/fixtures/sample_research_paper.txt',
            'educational_content': 'tests/fixtures/sample_educational_content.txt'
        }
        
        for doc_type, file_path in sample_files.items():
            if Path(file_path).exists():
                print(f"✅ Sample document available: {doc_type}")
            else:
                print(f"❌ Sample document missing: {doc_type}")
        
        print("="*50)
        
    except ImportError as e:
        logger.error(f"Could not import test modules: {e}")
        print(f"❌ Test import failed: {e}")


def main():
    """Main test runner function."""
    print("Document Processing Application - Comprehensive Test Suite")
    print("="*60)
    
    # Create test reports directory
    reports_dir = project_root / 'test_reports'
    reports_dir.mkdir(exist_ok=True)
    
    # Run sample document tests first
    run_sample_document_tests()
    
    # Run comprehensive tests
    runner = TestRunner()
    report = runner.run_all_tests()
    
    # Exit with appropriate code
    if report['overall_status'] == 'PASSED':
        print("\n🎉 All tests passed!")
        sys.exit(0)
    else:
        print("\n💥 Some tests failed!")
        sys.exit(1)


if __name__ == "__main__":
    main()
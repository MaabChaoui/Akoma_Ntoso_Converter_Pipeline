#!/usr/bin/env python3
"""
AKN Debug Analyzer - Comprehensive tool for analyzing conversion debug logs
Helps identify and troubleshoot issues in Arabic to AKN conversion
"""

import os
import sys
import json
import argparse
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Tuple, Optional
import xml.etree.ElementTree as ET

class AKNDebugAnalyzer:
    """Comprehensive analyzer for AKN conversion debug logs"""
    
    def __init__(self, session_path: str):
        """
        Initialize analyzer with session path
        
        Args:
            session_path: Path to debug session directory or session ID
        """
        if os.path.isdir(session_path):
            self.session_dir = Path(session_path)
        else:
            # Try to find session by ID
            self.session_dir = Path("akn_debug_logs") / session_path
        
        if not self.session_dir.exists():
            raise ValueError(f"Session directory not found: {self.session_dir}")
        
        self.prompts_dir = self.session_dir / "prompts"
        self.responses_dir = self.session_dir / "responses"
        self.errors_dir = self.session_dir / "errors"
        self.session_log_path = self.session_dir / "session_log.json"
        
        # Load session data
        self.session_data = self._load_session_data()
        self.chunks_info = self._load_chunks_info()
    
    def _load_session_data(self) -> Dict:
        """Load session log data"""
        if not self.session_log_path.exists():
            return {}
        
        with open(self.session_log_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def _load_chunks_info(self) -> List[Dict]:
        """Load chunks information"""
        chunks_info_path = self.session_dir / "chunks_info.json"
        if not chunks_info_path.exists():
            return []
        
        with open(chunks_info_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def analyze_session(self) -> Dict:
        """
        Perform comprehensive analysis of the session
        
        Returns:
            Dictionary with analysis results
        """
        analysis = {
            'session_id': self.session_data.get('session_id', 'Unknown'),
            'start_time': self.session_data.get('start_time', 'Unknown'),
            'statistics': self.session_data.get('statistics', {}),
            'failed_chunks': [],
            'partial_chunks': [],
            'successful_chunks': [],
            'error_patterns': {},
            'recommendations': []
        }
        
        # Categorize chunks
        for chunk in self.session_data.get('chunks_processed', []):
            status = chunk['final_status']
            if status == 'failed':
                analysis['failed_chunks'].append(chunk)
            elif status == 'partial_success':
                analysis['partial_chunks'].append(chunk)
            else:
                analysis['successful_chunks'].append(chunk)
        
        # Analyze error patterns
        analysis['error_patterns'] = self._analyze_error_patterns(analysis['failed_chunks'])
        
        # Generate recommendations
        analysis['recommendations'] = self._generate_recommendations(analysis)
        
        return analysis
    
    def _analyze_error_patterns(self, failed_chunks: List[Dict]) -> Dict:
        """Analyze patterns in failed chunks"""
        patterns = {
            'api_errors': 0,
            'xml_parse_errors': 0,
            'empty_responses': 0,
            'timeout_errors': 0,
            'other_errors': 0,
            'common_error_messages': {}
        }
        
        for chunk in failed_chunks:
            for attempt in chunk.get('attempts', []):
                error = attempt.get('error', '')
                status = attempt.get('status', '')
                
                if status == 'api_error':
                    patterns['api_errors'] += 1
                elif status == 'xml_parse_error':
                    patterns['xml_parse_errors'] += 1
                elif status == 'empty_response':
                    patterns['empty_responses'] += 1
                elif 'timeout' in error.lower():
                    patterns['timeout_errors'] += 1
                else:
                    patterns['other_errors'] += 1
                
                # Track common error messages
                if error:
                    error_key = error[:50]  # First 50 chars as key
                    patterns['common_error_messages'][error_key] = \
                        patterns['common_error_messages'].get(error_key, 0) + 1
        
        return patterns
    
    def _generate_recommendations(self, analysis: Dict) -> List[str]:
        """Generate recommendations based on analysis"""
        recommendations = []
        
        patterns = analysis['error_patterns']
        stats = analysis['statistics']
        
        # Check success rate
        success_rate = stats.get('success_rate', 100)
        if success_rate < 50:
            recommendations.append("⚠️ Low success rate detected. Consider reducing chunk size.")
        
        # Check for API errors
        if patterns['api_errors'] > 2:
            recommendations.append("🔌 Multiple API errors. Check your API credentials and quota.")
        
        # Check for XML parsing errors
        if patterns['xml_parse_errors'] > 3:
            recommendations.append("📝 Frequent XML parsing errors. The model may need better prompting.")
        
        # Check for empty responses
        if patterns['empty_responses'] > 2:
            recommendations.append("📭 Multiple empty responses. Check API connection and model availability.")
        
        # Check for timeout errors
        if patterns['timeout_errors'] > 0:
            recommendations.append("⏱️ Timeout errors detected. Consider smaller chunks or increasing timeout.")
        
        # Analyze chunk types that fail
        failed_chunk_types = {}
        for chunk in analysis['failed_chunks']:
            chunk_type = chunk.get('chunk_type', 'unknown')
            failed_chunk_types[chunk_type] = failed_chunk_types.get(chunk_type, 0) + 1
        
        if failed_chunk_types:
            most_failed_type = max(failed_chunk_types, key=failed_chunk_types.get)
            if failed_chunk_types[most_failed_type] > 2:
                recommendations.append(f"📊 Chunk type '{most_failed_type}' fails frequently. May need special handling.")
        
        # Check for article-heavy chunks
        large_article_chunks = []
        for chunk in analysis['failed_chunks']:
            if len(chunk.get('articles', [])) > 5:
                large_article_chunks.append(chunk['chunk_index'])
        
        if large_article_chunks:
            recommendations.append(f"📚 Chunks with many articles failed: {large_article_chunks}. Consider smaller chunks.")
        
        return recommendations if recommendations else ["✅ No specific issues detected. Check individual error logs."]
    
    def get_chunk_details(self, chunk_index: int) -> Dict:
        """Get detailed information about a specific chunk"""
        details = {
            'chunk_index': chunk_index,
            'prompt': None,
            'responses': [],
            'errors': [],
            'chunk_info': None,
            'processing_info': None
        }
        
        # Get chunk info
        if chunk_index < len(self.chunks_info):
            details['chunk_info'] = self.chunks_info[chunk_index]
        
        # Get processing info from session log
        for chunk in self.session_data.get('chunks_processed', []):
            if chunk['chunk_index'] == chunk_index:
                details['processing_info'] = chunk
                break
        
        # Read prompt
        prompt_file = self.prompts_dir / f"chunk_{chunk_index:03d}_prompt.txt"
        if prompt_file.exists():
            with open(prompt_file, 'r', encoding='utf-8') as f:
                details['prompt'] = f.read()
        
        # Read responses
        for response_file in self.responses_dir.glob(f"chunk_{chunk_index:03d}_*.xml"):
            with open(response_file, 'r', encoding='utf-8') as f:
                details['responses'].append({
                    'file': response_file.name,
                    'content': f.read()[:500] + "..." if len(f.read()) > 500 else f.read()
                })
        
        for response_file in self.responses_dir.glob(f"chunk_{chunk_index:03d}_*.txt"):
            with open(response_file, 'r', encoding='utf-8') as f:
                content = f.read()
                details['responses'].append({
                    'file': response_file.name,
                    'content': content[:500] + "..." if len(content) > 500 else content
                })
        
        # Read errors
        for error_file in self.errors_dir.glob(f"chunk_{chunk_index:03d}_*.txt"):
            with open(error_file, 'r', encoding='utf-8') as f:
                details['errors'].append({
                    'file': error_file.name,
                    'content': f.read()
                })
        
        return details
    
    def validate_responses(self) -> Dict[int, Dict]:
        """Validate all XML responses"""
        validation_results = {}
        
        for xml_file in self.responses_dir.glob("chunk_*_final.xml"):
            # Extract chunk index from filename
            chunk_index = int(xml_file.stem.split('_')[1])
            
            with open(xml_file, 'r', encoding='utf-8') as f:
                xml_content = f.read()
            
            validation = self._validate_xml(xml_content)
            validation_results[chunk_index] = validation
        
        return validation_results
    
    def _validate_xml(self, xml_content: str) -> Dict:
        """Validate XML content"""
        result = {
            'valid': False,
            'errors': [],
            'warnings': [],
            'element_count': 0,
            'has_articles': False,
            'article_count': 0
        }
        
        try:
            # Try to parse XML
            root = ET.fromstring(f"<root>{xml_content}</root>")
            result['valid'] = True
            
            # Count elements
            all_elements = root.findall('.//*')
            result['element_count'] = len(all_elements)
            
            # Check for articles
            articles = root.findall('.//article')
            result['has_articles'] = len(articles) > 0
            result['article_count'] = len(articles)
            
            # Check for common issues
            if result['element_count'] < 3:
                result['warnings'].append("Very few elements in response")
            
            if not result['has_articles']:
                result['warnings'].append("No articles found in response")
            
            # Check for error placeholders
            errors = root.findall(".//section[@status='error']")
            if errors:
                result['warnings'].append(f"Contains {len(errors)} error sections")
            
        except ET.ParseError as e:
            result['errors'].append(f"XML parsing error: {str(e)}")
        except Exception as e:
            result['errors'].append(f"Validation error: {str(e)}")
        
        return result
    
    def generate_report(self, output_file: str = None):
        """Generate comprehensive analysis report"""
        analysis = self.analyze_session()
        
        report_lines = []
        report_lines.append("=" * 70)
        report_lines.append("AKN CONVERSION DEBUG ANALYSIS REPORT")
        report_lines.append("=" * 70)
        report_lines.append(f"\nSession ID: {analysis['session_id']}")
        report_lines.append(f"Start Time: {analysis['start_time']}")
        report_lines.append(f"Session Directory: {self.session_dir}")
        
        # Statistics
        stats = analysis['statistics']
        report_lines.append("\n" + "-" * 40)
        report_lines.append("PROCESSING STATISTICS")
        report_lines.append("-" * 40)
        report_lines.append(f"Total Chunks: {stats.get('total_chunks', 0)}")
        report_lines.append(f"Successful: {stats.get('successful', 0)}")
        report_lines.append(f"Partial Success: {stats.get('partial_success', 0)}")
        report_lines.append(f"Failed: {stats.get('failed', 0)}")
        report_lines.append(f"Success Rate: {stats.get('success_rate', 0):.1f}%")
        
        # Error patterns
        if analysis['failed_chunks']:
            patterns = analysis['error_patterns']
            report_lines.append("\n" + "-" * 40)
            report_lines.append("ERROR PATTERNS")
            report_lines.append("-" * 40)
            report_lines.append(f"API Errors: {patterns['api_errors']}")
            report_lines.append(f"XML Parse Errors: {patterns['xml_parse_errors']}")
            report_lines.append(f"Empty Responses: {patterns['empty_responses']}")
            report_lines.append(f"Timeout Errors: {patterns['timeout_errors']}")
            report_lines.append(f"Other Errors: {patterns['other_errors']}")
            
            if patterns['common_error_messages']:
                report_lines.append("\nMost Common Error Messages:")
                for error_key, count in sorted(patterns['common_error_messages'].items(), 
                                             key=lambda x: x[1], reverse=True)[:3]:
                    report_lines.append(f"  - ({count}x) {error_key}...")
        
        # Failed chunks details
        if analysis['failed_chunks']:
            report_lines.append("\n" + "-" * 40)
            report_lines.append("FAILED CHUNKS DETAILS")
            report_lines.append("-" * 40)
            
            for chunk in analysis['failed_chunks'][:10]:  # First 10
                report_lines.append(f"\nChunk {chunk['chunk_index']}:")
                report_lines.append(f"  Type: {chunk.get('chunk_type', 'unknown')}")
                report_lines.append(f"  Lines: {chunk.get('lines', 'unknown')}")
                if chunk.get('articles'):
                    report_lines.append(f"  Articles: {', '.join(chunk['articles'][:5])}")
                
                # Show last error
                if chunk.get('attempts'):
                    last_attempt = chunk['attempts'][-1]
                    report_lines.append(f"  Final Status: {last_attempt.get('status', 'unknown')}")
                    if last_attempt.get('error'):
                        error_msg = last_attempt['error'][:100]
                        report_lines.append(f"  Error: {error_msg}...")
        
        # XML validation results
        report_lines.append("\n" + "-" * 40)
        report_lines.append("XML VALIDATION SUMMARY")
        report_lines.append("-" * 40)
        
        validation_results = self.validate_responses()
        valid_count = sum(1 for v in validation_results.values() if v['valid'])
        invalid_count = len(validation_results) - valid_count
        
        report_lines.append(f"Valid XML responses: {valid_count}")
        report_lines.append(f"Invalid XML responses: {invalid_count}")
        
        if invalid_count > 0:
            report_lines.append("\nInvalid XML chunks:")
            for chunk_idx, validation in validation_results.items():
                if not validation['valid']:
                    report_lines.append(f"  Chunk {chunk_idx}: {validation['errors'][0]}")
        
        # Recommendations
        report_lines.append("\n" + "-" * 40)
        report_lines.append("RECOMMENDATIONS")
        report_lines.append("-" * 40)
        for rec in analysis['recommendations']:
            report_lines.append(f"  {rec}")
        
        # File locations
        report_lines.append("\n" + "-" * 40)
        report_lines.append("DEBUG FILE LOCATIONS")
        report_lines.append("-" * 40)
        report_lines.append(f"Original Text: {self.session_dir}/original_text.txt")
        report_lines.append(f"Chunks Info: {self.session_dir}/chunks_info.json")
        report_lines.append(f"Session Log: {self.session_log_path}")
        report_lines.append(f"Prompts: {self.prompts_dir}/")
        report_lines.append(f"Responses: {self.responses_dir}/")
        report_lines.append(f"Errors: {self.errors_dir}/")
        
        report_lines.append("\n" + "=" * 70)
        report_lines.append("END OF REPORT")
        report_lines.append("=" * 70)
        
        report_text = "\n".join(report_lines)
        
        # Save or print report
        if output_file:
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(report_text)
            print(f"✅ Report saved to: {output_file}")
        else:
            print(report_text)
        
        return report_text
    
    def extract_failed_content(self, output_dir: str = None):
        """Extract original content from failed chunks for manual processing"""
        if not output_dir:
            output_dir = self.session_dir / "failed_chunks_content"
        
        output_path = Path(output_dir)
        output_path.mkdir(exist_ok=True)
        
        # Load original text
        original_text_path = self.session_dir / "original_text.txt"
        if not original_text_path.exists():
            print("❌ Original text not found")
            return
        
        with open(original_text_path, 'r', encoding='utf-8') as f:
            original_lines = f.readlines()
        
        # Extract failed chunks
        for chunk in self.session_data.get('chunks_processed', []):
            if chunk['final_status'] in ['failed', 'partial_success']:
                chunk_idx = chunk['chunk_index']
                
                # Get chunk info
                if chunk_idx < len(self.chunks_info):
                    chunk_info = self.chunks_info[chunk_idx]
                    
                    # Extract lines from original text
                    try:
                        lines_range = chunk_info['lines'].split('-')
                        start_line = int(lines_range[0])
                        end_line = int(lines_range[1])
                        
                        chunk_content = ''.join(original_lines[start_line:end_line+1])
                        
                        # Save to file
                        output_file = output_path / f"failed_chunk_{chunk_idx:03d}.txt"
                        with open(output_file, 'w', encoding='utf-8') as f:
                            f.write(f"# Failed Chunk {chunk_idx}\n")
                            f.write(f"# Type: {chunk_info.get('type', 'unknown')}\n")
                            f.write(f"# Lines: {start_line}-{end_line}\n")
                            f.write(f"# Status: {chunk['final_status']}\n")
                            f.write("# " + "="*60 + "\n\n")
                            f.write(chunk_content)
                        
                        print(f"✅ Extracted chunk {chunk_idx} to {output_file}")
                    
                    except Exception as e:
                        print(f"❌ Failed to extract chunk {chunk_idx}: {e}")
        
        print(f"\n📁 Failed chunks content saved to: {output_path}")

def main():
    """Main entry point for debug analyzer"""
    parser = argparse.ArgumentParser(
        description='Analyze AKN conversion debug logs',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python debug_analyzer.py 20241214_153045
  python debug_analyzer.py akn_debug_logs/20241214_153045 --report
  python debug_analyzer.py --list
  python debug_analyzer.py 20241214_153045 --chunk 5
  python debug_analyzer.py 20241214_153045 --extract-failed
        """
    )
    
    parser.add_argument('session', nargs='?', 
                       help='Session ID or path to session directory')
    parser.add_argument('--list', action='store_true',
                       help='List available sessions')
    parser.add_argument('--report', action='store_true',
                       help='Generate comprehensive report')
    parser.add_argument('--report-file', type=str,
                       help='Save report to file')
    parser.add_argument('--chunk', type=int,
                       help='Get details for specific chunk')
    parser.add_argument('--extract-failed', action='store_true',
                       help='Extract content from failed chunks')
    parser.add_argument('--extract-dir', type=str,
                       help='Directory to save extracted failed chunks')
    
    args = parser.parse_args()
    
    # List sessions
    if args.list:
        debug_root = Path("akn_debug_logs")
        if debug_root.exists():
            sessions = sorted([d for d in debug_root.iterdir() if d.is_dir()])
            if sessions:
                print("Available debug sessions:")
                print("-" * 40)
                for session_dir in sessions[-20:]:  # Last 20 sessions
                    session_log = session_dir / "session_log.json"
                    if session_log.exists():
                        with open(session_log, 'r') as f:
                            data = json.load(f)
                            stats = data.get('statistics', {})
                            print(f"{session_dir.name}: "
                                  f"{stats.get('total_chunks', 0)} chunks, "
                                  f"{stats.get('success_rate', 0):.0f}% success")
                    else:
                        print(f"{session_dir.name}: (no session log)")
            else:
                print("No debug sessions found")
        else:
            print("Debug logs directory not found")
        return
    
    # Require session for other operations
    if not args.session:
        print("Error: Session ID required (or use --list to see available sessions)")
        parser.print_help()
        return
    
    try:
        # Initialize analyzer
        analyzer = AKNDebugAnalyzer(args.session)
        
        # Generate report
        if args.report or args.report_file:
            analyzer.generate_report(args.report_file)
        
        # Get chunk details
        elif args.chunk is not None:
            details = analyzer.get_chunk_details(args.chunk)
            
            print(f"\n{'='*60}")
            print(f"CHUNK {args.chunk} DETAILS")
            print('='*60)
            
            if details['chunk_info']:
                print(f"\nChunk Info:")
                print(f"  Type: {details['chunk_info'].get('type', 'unknown')}")
                print(f"  Lines: {details['chunk_info'].get('lines', 'unknown')}")
                print(f"  Size: {details['chunk_info'].get('size', 0)} chars")
                if details['chunk_info'].get('articles'):
                    print(f"  Articles: {', '.join(details['chunk_info']['articles'])}")
            
            if details['processing_info']:
                print(f"\nProcessing Info:")
                print(f"  Final Status: {details['processing_info']['final_status']}")
                print(f"  Attempts: {len(details['processing_info'].get('attempts', []))}")
            
            if details['errors']:
                print(f"\nErrors ({len(details['errors'])}):")
                for error in details['errors']:
                    print(f"  - {error['file']}")
            
            if details['prompt']:
                print(f"\nPrompt Preview:")
                print(details['prompt'][:500] + "..." if len(details['prompt']) > 500 else details['prompt'])
        
        # Extract failed chunks
        elif args.extract_failed:
            analyzer.extract_failed_content(args.extract_dir)
        
        # Default: show analysis
        else:
            analysis = analyzer.analyze_session()
            
            print(f"\n{'='*60}")
            print(f"SESSION ANALYSIS: {analysis['session_id']}")
            print('='*60)
            
            stats = analysis['statistics']
            print(f"\n📊 Statistics:")
            print(f"  Total: {stats.get('total_chunks', 0)}")
            print(f"  Success: {stats.get('successful', 0)}")
            print(f"  Partial: {stats.get('partial_success', 0)}")
            print(f"  Failed: {stats.get('failed', 0)}")
            print(f"  Success Rate: {stats.get('success_rate', 0):.1f}%")
            
            if analysis['recommendations']:
                print(f"\n💡 Recommendations:")
                for rec in analysis['recommendations']:
                    print(f"  {rec}")
            
            print(f"\n📁 Session directory: {analyzer.session_dir}")
            print(f"   Run with --report for detailed analysis")
            print(f"   Run with --extract-failed to extract failed chunks")
    
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()

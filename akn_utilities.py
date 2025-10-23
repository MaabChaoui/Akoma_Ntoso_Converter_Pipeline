"""
Enhanced Utilities and Example Usage for Arabic to AKN Converter
Includes validation, batch processing, and advanced features
"""

import os
import json
import logging
from typing import List, Dict, Optional, Tuple
from pathlib import Path
import xml.etree.ElementTree as ET
from datetime import datetime
import asyncio
from concurrent.futures import ThreadPoolExecutor
import hashlib

# Import main converter
from arabic_to_akn_converter import (
    ArabicToAKNConverter,
    LegalChunk,
    ArabicLegalTextChunker,
    GeminiAKNProcessor
)

class EnhancedAKNValidator:
    """Validates AKN XML output against standards"""
    
    def __init__(self):
        self.required_elements = [
            'akomaNtoso', 'act', 'meta', 'body'
        ]
        self.article_pattern = r'article_[0-9]+(_[a-z]+)?'
        
    def validate_xml(self, xml_path: str) -> Tuple[bool, List[str]]:
        """
        Validate an AKN XML file
        
        Returns:
            Tuple of (is_valid, list_of_issues)
        """
        issues = []
        
        try:
            tree = ET.parse(xml_path)
            root = tree.getroot()
            
            # Check namespace
            if 'akn' not in root.tag and 'akomaNtoso' not in root.tag:
                issues.append("Missing AKN namespace or root element")
            
            # Check required elements
            for elem_name in self.required_elements:
                if not root.findall(f'.//{elem_name}'):
                    issues.append(f"Missing required element: {elem_name}")
            
            # Check article structure
            articles = root.findall('.//article')
            if not articles:
                issues.append("No articles found in document")
            
            # Validate article IDs
            article_ids = set()
            for article in articles:
                eid = article.get('eId')
                if not eid:
                    issues.append("Article missing eId attribute")
                elif eid in article_ids:
                    issues.append(f"Duplicate article ID: {eid}")
                article_ids.add(eid)
            
            # Check for proper content structure
            for article in articles:
                if not article.findall('.//num'):
                    issues.append(f"Article {article.get('eId', 'unknown')} missing number element")
            
        except ET.ParseError as e:
            issues.append(f"XML parsing error: {str(e)}")
        except Exception as e:
            issues.append(f"Validation error: {str(e)}")
        
        is_valid = len(issues) == 0
        return is_valid, issues

class BatchAKNProcessor:
    """Process multiple legal documents in batch"""
    
    def __init__(self, max_workers: int = 3):
        self.converter = ArabicToAKNConverter()
        self.validator = EnhancedAKNValidator()
        self.max_workers = max_workers
        
    def process_directory(self, input_dir: str, output_dir: str) -> Dict[str, Dict]:
        """
        Process all .txt files in a directory
        
        Returns:
            Dictionary with processing results for each file
        """
        input_path = Path(input_dir)
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        
        # Find all .txt files
        txt_files = list(input_path.glob('*.txt'))
        
        results = {}
        
        logging.info(f"Found {len(txt_files)} files to process")
        
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            futures = []
            
            for txt_file in txt_files:
                future = executor.submit(
                    self._process_single_file,
                    txt_file,
                    output_path
                )
                futures.append((txt_file.name, future))
            
            for filename, future in futures:
                try:
                    result = future.result()
                    results[filename] = result
                except Exception as e:
                    results[filename] = {
                        'status': 'error',
                        'error': str(e)
                    }
        
        # Save batch report
        report_path = output_path / 'batch_report.json'
        with open(report_path, 'w', encoding='utf-8') as f:
            json.dump(results, f, ensure_ascii=False, indent=2)
        
        return results
    
    def _process_single_file(self, input_file: Path, output_dir: Path) -> Dict:
        """Process a single file"""
        result = {
            'status': 'pending',
            'input_file': str(input_file),
            'output_file': None,
            'validation': None,
            'processing_time': None
        }
        
        start_time = datetime.now()
        
        try:
            # Generate output filename
            output_file = output_dir / f"{input_file.stem}_akn.xml"
            
            # Convert file
            self.converter.convert_file(str(input_file), str(output_file))
            
            # Validate output
            is_valid, issues = self.validator.validate_xml(str(output_file))
            
            result['status'] = 'success' if is_valid else 'warning'
            result['output_file'] = str(output_file)
            result['validation'] = {
                'is_valid': is_valid,
                'issues': issues
            }
            
        except Exception as e:
            result['status'] = 'error'
            result['error'] = str(e)
        
        result['processing_time'] = (datetime.now() - start_time).total_seconds()
        
        return result

class AKNPostProcessor:
    """Post-process AKN XML for enhanced quality"""
    
    def __init__(self):
        self.enhancements = []
    
    def enhance_xml(self, xml_path: str, output_path: str = None) -> str:
        """
        Apply post-processing enhancements to AKN XML
        """
        if not output_path:
            output_path = xml_path.replace('.xml', '_enhanced.xml')
        
        tree = ET.parse(xml_path)
        root = tree.getroot()
        
        # Apply enhancements
        self._add_table_of_contents(root)
        self._add_cross_references(root)
        self._normalize_dates(root)
        self._add_semantic_markup(root)
        
        # Save enhanced version
        tree.write(output_path, encoding='utf-8', xml_declaration=True)
        
        return output_path
    
    def _add_table_of_contents(self, root: ET.Element):
        """Generate and add table of contents"""
        # Find or create preface
        act = root.find('.//act')
        if act is None:
            return
        
        preface = act.find('preface')
        if preface is None:
            preface = ET.Element('preface')
            act.insert(0, preface)
        
        # Create TOC
        toc = ET.SubElement(preface, 'toc')
        
        # Add books
        for book in root.findall('.//book'):
            toc_item = ET.SubElement(toc, 'tocItem')
            toc_item.set('href', f"#{book.get('eId', '')}")
            toc_item.text = book.findtext('.//heading', 'Book')
            
            # Add chapters
            for chapter in book.findall('.//chapter'):
                chapter_item = ET.SubElement(toc_item, 'tocItem')
                chapter_item.set('href', f"#{chapter.get('eId', '')}")
                chapter_item.text = chapter.findtext('.//heading', 'Chapter')
    
    def _add_cross_references(self, root: ET.Element):
        """Identify and mark cross-references between articles"""
        # Pattern for article references in Arabic
        ref_patterns = [
            r'المادة\s+(\d+)',
            r'المواد\s+(\d+(?:\s*،\s*\d+)*)',
        ]
        
        for elem in root.iter():
            if elem.text:
                for pattern in ref_patterns:
                    import re
                    matches = re.finditer(pattern, elem.text)
                    for match in matches:
                        # Create ref element
                        ref = ET.Element('ref')
                        ref.set('href', f"#article_{match.group(1)}")
                        ref.text = match.group(0)
    
    def _normalize_dates(self, root: ET.Element):
        """Normalize date formats throughout the document"""
        # Convert Hijri dates to Gregorian where possible
        # Add ISO format dates
        pass
    
    def _add_semantic_markup(self, root: ET.Element):
        """Add semantic markup for definitions, obligations, etc."""
        # Mark definitions
        for elem in root.iter():
            if elem.text and 'هي' in elem.text and 'تعريف' in elem.text:
                elem.set('class', 'definition')
        
        # Mark obligations
        obligation_keywords = ['يجب', 'يلزم', 'على']
        for elem in root.iter():
            if elem.text and any(kw in elem.text for kw in obligation_keywords):
                elem.set('class', 'obligation')

class SmartChunkingStrategy:
    """Advanced chunking strategies for complex documents"""
    
    @staticmethod
    def chunk_by_semantic_units(text: str, max_size: int = 3000) -> List[LegalChunk]:
        """
        Chunk based on semantic units (complete legal provisions)
        """
        chunker = ArabicLegalTextChunker()
        
        # First, identify all semantic boundaries
        boundaries = []
        lines = text.split('\n')
        
        for i, line in enumerate(lines):
            # Major boundaries (books, chapters)
            if any(marker in line for marker in ['الكتاب', 'الباب']):
                boundaries.append({'line': i, 'type': 'major', 'strength': 10})
            
            # Medium boundaries (sections, subsections)
            elif any(marker in line for marker in ['الفصل', 'القسم']):
                boundaries.append({'line': i, 'type': 'medium', 'strength': 5})
            
            # Minor boundaries (articles)
            elif 'المادة' in line:
                boundaries.append({'line': i, 'type': 'minor', 'strength': 2})
        
        # Create chunks based on boundaries and size constraints
        chunks = []
        current_chunk = []
        current_size = 0
        
        for i, line in enumerate(lines):
            line_size = len(line)
            
            # Check if we're at a boundary
            boundary = next((b for b in boundaries if b['line'] == i), None)
            
            if boundary and current_size + line_size > max_size:
                # Create chunk at boundary
                if current_chunk:
                    chunks.append(chunker._create_chunk(
                        current_chunk, [], [], 
                        i - len(current_chunk), i - 1
                    ))
                    current_chunk = []
                    current_size = 0
            
            current_chunk.append(line)
            current_size += line_size
            
            # Force chunk if too large
            if current_size > max_size * 1.2:
                chunks.append(chunker._create_chunk(
                    current_chunk, [], [],
                    i - len(current_chunk) + 1, i
                ))
                current_chunk = []
                current_size = 0
        
        # Add remaining
        if current_chunk:
            chunks.append(chunker._create_chunk(
                current_chunk, [], [],
                len(lines) - len(current_chunk), len(lines) - 1
            ))
        
        return chunks

# ===================== EXAMPLE USAGE =====================

def example_simple_conversion():
    """Example: Simple single file conversion"""
    
    print("=" * 60)
    print("EXAMPLE 1: Simple Conversion")
    print("=" * 60)
    
    # Initialize converter
    converter = ArabicToAKNConverter()
    
    # Convert a single file
    input_file = "family_law.txt"
    output_file = "family_law_akn.xml"
    
    try:
        result = converter.convert_file(input_file, output_file)
        print(f"✓ Conversion successful!")
        print(f"  Input:  {input_file}")
        print(f"  Output: {result}")
        
        # Validate the output
        validator = EnhancedAKNValidator()
        is_valid, issues = validator.validate_xml(result)
        
        if is_valid:
            print("✓ XML validation passed!")
        else:
            print("⚠ XML validation issues:")
            for issue in issues:
                print(f"  - {issue}")
                
    except Exception as e:
        print(f"✗ Conversion failed: {e}")

def example_batch_processing():
    """Example: Batch process multiple files"""
    
    print("\n" + "=" * 60)
    print("EXAMPLE 2: Batch Processing")
    print("=" * 60)
    
    # Initialize batch processor
    processor = BatchAKNProcessor(max_workers=3)
    
    # Process all files in a directory
    input_directory = "./legal_texts"
    output_directory = "./akn_output"
    
    print(f"Processing all .txt files in: {input_directory}")
    
    results = processor.process_directory(input_directory, output_directory)
    
    # Print summary
    success_count = sum(1 for r in results.values() if r['status'] == 'success')
    warning_count = sum(1 for r in results.values() if r['status'] == 'warning')
    error_count = sum(1 for r in results.values() if r['status'] == 'error')
    
    print(f"\nBatch Processing Complete:")
    print(f"  ✓ Success: {success_count} files")
    print(f"  ⚠ Warning: {warning_count} files")
    print(f"  ✗ Error:   {error_count} files")
    
    # Show details for any errors
    for filename, result in results.items():
        if result['status'] == 'error':
            print(f"\nError in {filename}: {result.get('error', 'Unknown error')}")

def example_with_post_processing():
    """Example: Convert and enhance with post-processing"""
    
    print("\n" + "=" * 60)
    print("EXAMPLE 3: Conversion with Post-Processing")
    print("=" * 60)
    
    # Step 1: Convert
    converter = ArabicToAKNConverter()
    xml_file = converter.convert_file("family_law.txt", "family_law_basic.xml")
    print(f"✓ Basic conversion complete: {xml_file}")
    
    # Step 2: Post-process
    post_processor = AKNPostProcessor()
    enhanced_file = post_processor.enhance_xml(xml_file, "family_law_enhanced.xml")
    print(f"✓ Post-processing complete: {enhanced_file}")
    
    # Step 3: Validate both versions
    validator = EnhancedAKNValidator()
    
    basic_valid, basic_issues = validator.validate_xml(xml_file)
    enhanced_valid, enhanced_issues = validator.validate_xml(enhanced_file)
    
    print(f"\nValidation Results:")
    print(f"  Basic version:    {'✓ Valid' if basic_valid else f'⚠ {len(basic_issues)} issues'}")
    print(f"  Enhanced version: {'✓ Valid' if enhanced_valid else f'⚠ {len(enhanced_issues)} issues'}")

def example_custom_chunking():
    """Example: Using custom chunking strategies"""
    
    print("\n" + "=" * 60)
    print("EXAMPLE 4: Custom Chunking Strategy")
    print("=" * 60)
    
    # Read the text
    with open("family_law.txt", 'r', encoding='utf-8') as f:
        text = f.read()
    
    # Use semantic chunking
    chunks = SmartChunkingStrategy.chunk_by_semantic_units(text, max_size=2500)
    
    print(f"Created {len(chunks)} semantic chunks:")
    for i, chunk in enumerate(chunks[:5]):  # Show first 5
        print(f"  Chunk {i+1}: {chunk.chunk_type} ({len(chunk.content)} chars)")
        if chunk.hierarchy_path:
            print(f"    Hierarchy: {' > '.join(chunk.hierarchy_path)}")
        if chunk.article_numbers:
            print(f"    Articles: {', '.join(chunk.article_numbers)}")

def example_monitoring_and_logging():
    """Example: Detailed monitoring and logging"""
    
    print("\n" + "=" * 60)
    print("EXAMPLE 5: Monitoring and Logging")
    print("=" * 60)
    
    # Configure detailed logging
    logging.basicConfig(
        level=logging.DEBUG,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('akn_conversion_detailed.log', encoding='utf-8'),
            logging.StreamHandler()
        ]
    )
    
    # Create converter with monitoring
    converter = ArabicToAKNConverter()
    
    # Add progress callback
    def progress_callback(chunk_num, total_chunks, status):
        percent = (chunk_num / total_chunks) * 100
        print(f"Progress: {percent:.1f}% - Chunk {chunk_num}/{total_chunks} - {status}")
    
    # Note: You'd need to modify the converter to support callbacks
    # This is just an example of how you might structure it
    
    print("Starting conversion with detailed monitoring...")
    result = converter.convert_file("family_law.txt")
    
    print(f"\n✓ Conversion complete!")
    print(f"  Check akn_conversion_detailed.log for full details")

# ===================== MAIN EXECUTION =====================

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        # Command line usage
        if sys.argv[1] == "simple":
            example_simple_conversion()
        elif sys.argv[1] == "batch":
            example_batch_processing()
        elif sys.argv[1] == "enhance":
            example_with_post_processing()
        elif sys.argv[1] == "chunk":
            example_custom_chunking()
        elif sys.argv[1] == "monitor":
            example_monitoring_and_logging()
        else:
            # Direct file conversion
            converter = ArabicToAKNConverter()
            output = converter.convert_file(sys.argv[1])
            print(f"Converted: {output}")
    else:
        # Show all examples
        print("Arabic to Akoma Ntoso Converter - Examples")
        print("=" * 60)
        print("\nUsage:")
        print("  python akn_utilities.py simple   - Simple conversion example")
        print("  python akn_utilities.py batch    - Batch processing example")
        print("  python akn_utilities.py enhance  - Post-processing example")
        print("  python akn_utilities.py chunk    - Custom chunking example")
        print("  python akn_utilities.py monitor  - Monitoring example")
        print("  python akn_utilities.py <file>   - Convert a specific file")
        print("\nRunning simple conversion example...")
        print()
        
        example_simple_conversion()
"""
Arabic Legal Text to Akoma Ntoso XML Converter
A comprehensive pipeline for converting Arabic legal documents to AKN format using Gemini 2.5 Pro
"""

import re
import json
import logging
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass, field
from datetime import datetime
import vertexai
from langchain_google_vertexai import ChatVertexAI
from langchain_core.messages import HumanMessage

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('akn_conversion.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)

# Initialize Vertex AI for Gemini
PROJECT_ID = "authentic-bongo-475512-s8"
REGION = "us-central1"

@dataclass
class LegalChunk:
    """Represents a chunk of legal text with its metadata"""
    content: str
    chunk_type: str  # 'book', 'chapter', 'section', 'subsection', 'article', 'mixed'
    hierarchy_path: List[str] = field(default_factory=list)
    article_numbers: List[str] = field(default_factory=list)
    start_line: int = 0
    end_line: int = 0

class ArabicLegalTextChunker:
    """Intelligent chunker for Arabic legal texts that preserves hierarchical structure"""
    
    def __init__(self):
        # Arabic hierarchical markers
        self.hierarchy_patterns = {
            'book': r'الكتاب\s+(\S+)',
            'chapter': r'الباب\s+(\S+)',
            'section': r'الفصل\s+(\S+)',
            'subsection': r'القسم\s+(\S+)'
        }
        
        # Article patterns
        self.article_pattern = r'المادة\s+([0-9]+(?:\s+مكرر(?:\s+[0-9]+)?)?)'
        
        # Article status patterns
        self.status_patterns = {
            'modified': r'\(معدلة\)',
            'new': r'\(جديدة\)',
            'repealed': r'\(ملغاة\)',
            'added': r'\(مضافة\)'
        }
        
    def identify_line_type(self, line: str) -> Tuple[str, Optional[str]]:
        """Identify the type of a line (hierarchy level or article)"""
        line = line.strip()
        
        # Check for hierarchy markers
        for level, pattern in self.hierarchy_patterns.items():
            match = re.search(pattern, line)
            if match:
                return level, match.group(1) if match.groups() else None
                
        # Check for article
        match = re.search(self.article_pattern, line)
        if match:
            return 'article', match.group(1)
            
        return 'content', None
    
    def chunk_text(self, text: str, max_chunk_size: int = 3000) -> List[LegalChunk]:
        """
        Intelligently chunk legal text preserving structure
        
        Args:
            text: The full legal text
            max_chunk_size: Maximum size of each chunk (in characters)
        
        Returns:
            List of LegalChunk objects
        """
        lines = text.split('\n')
        chunks = []
        current_chunk_lines = []
        current_hierarchy = []
        current_articles = []
        chunk_start_line = 0
        
        for i, line in enumerate(lines):
            line_type, identifier = self.identify_line_type(line)
            
            # Update hierarchy tracking
            if line_type in self.hierarchy_patterns:
                # Check if we need to start a new chunk (hierarchy change at high level)
                if line_type in ['book', 'chapter'] and current_chunk_lines:
                    # Save current chunk
                    chunks.append(self._create_chunk(
                        current_chunk_lines, 
                        current_hierarchy, 
                        current_articles,
                        chunk_start_line, 
                        i - 1
                    ))
                    current_chunk_lines = []
                    current_articles = []
                    chunk_start_line = i
                
                # Update hierarchy path
                level_index = list(self.hierarchy_patterns.keys()).index(line_type)
                current_hierarchy = current_hierarchy[:level_index]
                current_hierarchy.append(f"{line_type}:{identifier if identifier else 'unknown'}")
            
            # Track articles
            elif line_type == 'article':
                current_articles.append(identifier)
                
                # Check if we should start a new chunk (size limit)
                current_text = '\n'.join(current_chunk_lines + [line])
                if len(current_text) > max_chunk_size and current_chunk_lines:
                    # Save current chunk before this article
                    chunks.append(self._create_chunk(
                        current_chunk_lines,
                        current_hierarchy,
                        current_articles[:-1],  # Exclude current article
                        chunk_start_line,
                        i - 1
                    ))
                    current_chunk_lines = []
                    current_articles = [identifier]  # Start with current article
                    chunk_start_line = i
            
            current_chunk_lines.append(line)
            
            # Check size limit
            if len('\n'.join(current_chunk_lines)) > max_chunk_size:
                # Try to find a good breaking point (end of article)
                best_break = self._find_article_boundary(current_chunk_lines)
                if best_break > 0:
                    # Split at article boundary
                    chunks.append(self._create_chunk(
                        current_chunk_lines[:best_break],
                        current_hierarchy,
                        current_articles,
                        chunk_start_line,
                        chunk_start_line + best_break - 1
                    ))
                    current_chunk_lines = current_chunk_lines[best_break:]
                    current_articles = []
                    chunk_start_line = chunk_start_line + best_break
        
        # Add remaining chunk
        if current_chunk_lines:
            chunks.append(self._create_chunk(
                current_chunk_lines,
                current_hierarchy,
                current_articles,
                chunk_start_line,
                len(lines) - 1
            ))
        
        return chunks
    
    def _create_chunk(self, lines: List[str], hierarchy: List[str], 
                      articles: List[str], start: int, end: int) -> LegalChunk:
        """Create a LegalChunk object"""
        content = '\n'.join(lines)
        
        # Determine chunk type
        if articles:
            chunk_type = 'article' if len(articles) == 1 else 'mixed'
        elif any(h.startswith('book:') for h in hierarchy):
            chunk_type = 'book'
        elif any(h.startswith('chapter:') for h in hierarchy):
            chunk_type = 'chapter'
        elif any(h.startswith('section:') for h in hierarchy):
            chunk_type = 'section'
        else:
            chunk_type = 'mixed'
        
        return LegalChunk(
            content=content,
            chunk_type=chunk_type,
            hierarchy_path=hierarchy.copy(),
            article_numbers=articles.copy(),
            start_line=start,
            end_line=end
        )
    
    def _find_article_boundary(self, lines: List[str]) -> int:
        """Find the best line to break at (preferably at article boundaries)"""
        for i in range(len(lines) - 1, 0, -1):
            if re.search(self.article_pattern, lines[i]):
                # Return the line before the new article starts
                return i
        return -1

class AkomaNtosoPromptBuilder:
    """Builds prompts for Gemini to extract AKN metadata from legal text chunks"""
    
    def __init__(self):
        self.base_prompt_template = """You are an expert in converting Arabic legal texts to Akoma Ntoso XML format.

Given the following Arabic legal text chunk, extract and structure it according to the Akoma Ntoso standard.

**Context:**
- Document Type: {doc_type}
- Hierarchy Path: {hierarchy_path}
- Chunk Type: {chunk_type}

**Text to Convert:**
{text}

**Instructions:**
1. Identify all structural elements (books, chapters, sections, articles, etc.)
2. Extract metadata for each article including:
   - Article number (including مكرر variants)
   - Status (معدلة/modified, جديدة/new, ملغاة/repealed, مضافة/added)
   - Content with proper paragraph and list structure
3. Preserve the exact hierarchical structure
4. Handle cross-references properly
5. Identify and mark definitions, obligations, and rights

**Output Format:**
Provide valid Akoma Ntoso XML for this chunk. Include proper namespacing and structure.
Use these AKN elements appropriately:
- <book>, <chapter>, <section>, <subsection> for hierarchy
- <article> for articles with proper @eId attributes
- <num> for article numbers
- <heading> for headings
- <paragraph> and <list> for content structure
- <ref> for cross-references
- <def> for definitions

Return ONLY the XML without any additional explanation."""

    def build_prompt(self, chunk: LegalChunk, doc_metadata: Dict) -> str:
        """Build a prompt for a specific chunk"""
        hierarchy_str = ' > '.join(chunk.hierarchy_path) if chunk.hierarchy_path else 'Root Level'
        
        prompt = self.base_prompt_template.format(
            doc_type=doc_metadata.get('doc_type', 'قانون'),
            hierarchy_path=hierarchy_str,
            chunk_type=chunk.chunk_type,
            text=chunk.content
        )
        
        # Add specific instructions based on chunk type
        if chunk.chunk_type == 'article':
            prompt += "\n\nFocus on detailed article structure including all paragraphs, lists, and sub-items."
        elif chunk.chunk_type in ['book', 'chapter']:
            prompt += "\n\nFocus on the hierarchical structure and any introductory provisions."
        
        return prompt

class GeminiAKNProcessor:
    """Processes chunks through Gemini API for AKN conversion"""
    
    def __init__(self, project_id: str = PROJECT_ID, region: str = REGION):
        vertexai.init(project=project_id, location=region)
        self.llm = ChatVertexAI(
            model="gemini-2.5-pro",
            temperature=0.0,
            max_output_tokens=8192  # Increased for longer XML outputs
        )
        logging.info("✓ Gemini 2.5 Pro initialized for AKN conversion")
    
    def process_chunk(self, chunk: LegalChunk, prompt: str, retry_count: int = 3) -> Optional[str]:
        """Process a single chunk through Gemini API"""
        for attempt in range(retry_count):
            try:
                logging.info(f"Processing chunk (lines {chunk.start_line}-{chunk.end_line}), attempt {attempt + 1}")
                
                result = self.llm.invoke([HumanMessage(content=prompt)])
                
                if result and result.content:
                    xml_content = result.content.strip()
                    
                    # Clean up the response (remove markdown if present)
                    xml_content = self._clean_xml_response(xml_content)
                    
                    # Validate basic XML structure
                    try:
                        ET.fromstring(f"<root>{xml_content}</root>")
                        return xml_content
                    except ET.ParseError as e:
                        logging.warning(f"XML parsing error on attempt {attempt + 1}: {e}")
                        if attempt == retry_count - 1:
                            # On last attempt, return raw content
                            return xml_content
                
            except Exception as e:
                logging.error(f"Gemini API error on attempt {attempt + 1}: {str(e)}")
                if attempt == retry_count - 1:
                    return None
        
        return None
    
    def _clean_xml_response(self, response: str) -> str:
        """Clean up XML response from potential formatting issues"""
        # Remove markdown code blocks if present
        response = re.sub(r'^```xml\s*', '', response)
        response = re.sub(r'^```\s*', '', response)
        response = re.sub(r'\s*```$', '', response)
        
        # Remove any leading/trailing whitespace
        response = response.strip()
        
        return response

class AKNMerger:
    """Merges multiple AKN XML chunks into a complete document"""
    
    def __init__(self):
        self.namespaces = {
            'akn': 'http://docs.oasis-open.org/legaldocml/ns/akn/3.0'
        }
    
    def merge_chunks(self, xml_chunks: List[str], doc_metadata: Dict) -> str:
        """Merge multiple XML chunks into a complete AKN document"""
        
        # Create root AKN structure
        root = self._create_akn_root(doc_metadata)
        
        # Parse and merge chunks
        body = root.find('.//akn:body', self.namespaces)
        if body is None:
            body = ET.SubElement(root.find('.//akn:act', self.namespaces), 'body')
        
        for i, chunk_xml in enumerate(xml_chunks):
            if chunk_xml:
                try:
                    # Wrap in temporary root for parsing
                    chunk_root = ET.fromstring(f'<temp xmlns:akn="{self.namespaces["akn"]}">{chunk_xml}</temp>')
                    
                    # Add all elements from chunk to body
                    for elem in chunk_root:
                        body.append(elem)
                        
                except ET.ParseError as e:
                    logging.error(f"Failed to parse chunk {i}: {e}")
                    # Create error placeholder
                    error_elem = ET.SubElement(body, 'section')
                    error_elem.set('eId', f'error_{i}')
                    error_text = ET.SubElement(error_elem, 'content')
                    error_p = ET.SubElement(error_text, 'p')
                    error_p.text = f"[Error processing chunk {i}]"
        
        # Convert to string with proper formatting
        return self._prettify_xml(root)
    
    def _create_akn_root(self, metadata: Dict) -> ET.Element:
        """Create the root AKN structure with metadata"""
        
        # Create root akomaNtoso element
        akn_ns = self.namespaces['akn']
        root = ET.Element(f'{{{akn_ns}}}akomaNtoso')
        root.set('xmlns:akn', akn_ns)
        
        # Create act element
        act = ET.SubElement(root, f'{{{akn_ns}}}act')
        
        # Add metadata section
        meta = ET.SubElement(act, f'{{{akn_ns}}}meta')
        
        # Identification
        identification = ET.SubElement(meta, f'{{{akn_ns}}}identification')
        work = ET.SubElement(identification, f'{{{akn_ns}}}FRBRWork')
        
        # Work metadata
        uri = ET.SubElement(work, f'{{{akn_ns}}}FRBRuri')
        uri.set('value', metadata.get('uri', '/akn/dz/act/1984-06-09/family-code'))
        
        date_elem = ET.SubElement(work, f'{{{akn_ns}}}FRBRdate')
        date_elem.set('date', metadata.get('date', '1984-06-09'))
        date_elem.set('name', 'enactment')
        
        author = ET.SubElement(work, f'{{{akn_ns}}}FRBRauthor')
        author.set('href', '#algerianParliament')
        
        # Expression
        expression = ET.SubElement(identification, f'{{{akn_ns}}}FRBRExpression')
        expr_uri = ET.SubElement(expression, f'{{{akn_ns}}}FRBRuri')
        expr_uri.set('value', metadata.get('uri', '/akn/dz/act/1984-06-09/family-code') + '/ara@')
        
        expr_date = ET.SubElement(expression, f'{{{akn_ns}}}FRBRdate')
        expr_date.set('date', metadata.get('date', '1984-06-09'))
        expr_date.set('name', 'publication')
        
        expr_author = ET.SubElement(expression, f'{{{akn_ns}}}FRBRauthor')
        expr_author.set('href', '#algerianParliament')
        
        language = ET.SubElement(expression, f'{{{akn_ns}}}FRBRlanguage')
        language.set('language', 'ara')
        
        # Manifestation
        manifestation = ET.SubElement(identification, f'{{{akn_ns}}}FRBRManifestation')
        manif_uri = ET.SubElement(manifestation, f'{{{akn_ns}}}FRBRuri')
        manif_uri.set('value', metadata.get('uri', '/akn/dz/act/1984-06-09/family-code') + '/ara@.xml')
        
        manif_date = ET.SubElement(manifestation, f'{{{akn_ns}}}FRBRdate')
        manif_date.set('date', datetime.now().strftime('%Y-%m-%d'))
        manif_date.set('name', 'generation')
        
        manif_author = ET.SubElement(manifestation, f'{{{akn_ns}}}FRBRauthor')
        manif_author.set('href', '#aknConverter')
        
        # Add preface if title exists
        if metadata.get('title'):
            preface = ET.SubElement(act, f'{{{akn_ns}}}preface')
            doc_title = ET.SubElement(preface, f'{{{akn_ns}}}docTitle')
            doc_title.text = metadata['title']
        
        # Add body (will be populated with chunks)
        ET.SubElement(act, f'{{{akn_ns}}}body')
        
        return root
    
    def _prettify_xml(self, elem: ET.Element) -> str:
        """Return a pretty-printed XML string"""
        from xml.dom import minidom
        
        rough_string = ET.tostring(elem, encoding='unicode')
        reparsed = minidom.parseString(rough_string)
        
        # Pretty print with proper indentation
        pretty_xml = reparsed.toprettyxml(indent="  ")
        
        # Remove extra blank lines
        lines = pretty_xml.split('\n')
        lines = [line for line in lines if line.strip()]
        
        return '\n'.join(lines)

class ArabicToAKNConverter:
    """Main converter class that orchestrates the entire pipeline"""
    
    def __init__(self):
        self.chunker = ArabicLegalTextChunker()
        self.prompt_builder = AkomaNtosoPromptBuilder()
        self.processor = GeminiAKNProcessor()
        self.merger = AKNMerger()
        
        logging.info("✓ Arabic to AKN Converter initialized")
    
    def convert_file(self, input_path: str, output_path: str = None) -> str:
        """
        Convert an Arabic legal text file to Akoma Ntoso XML
        
        Args:
            input_path: Path to input .txt file
            output_path: Optional path for output XML file
            
        Returns:
            Path to the generated XML file
        """
        
        # Read input file
        logging.info(f"Reading file: {input_path}")
        with open(input_path, 'r', encoding='utf-8') as f:
            text = f.read()
        
        # Extract document metadata
        doc_metadata = self._extract_document_metadata(text)
        logging.info(f"Document metadata: {doc_metadata}")
        
        # Chunk the text
        logging.info("Chunking text...")
        chunks = self.chunker.chunk_text(text)
        logging.info(f"Created {len(chunks)} chunks")
        
        # Process each chunk
        xml_chunks = []
        for i, chunk in enumerate(chunks):
            logging.info(f"Processing chunk {i+1}/{len(chunks)}")
            
            # Build prompt
            prompt = self.prompt_builder.build_prompt(chunk, doc_metadata)
            
            # Process through Gemini
            xml_result = self.processor.process_chunk(chunk, prompt)
            
            if xml_result:
                xml_chunks.append(xml_result)
                logging.info(f"✓ Chunk {i+1} processed successfully")
            else:
                logging.warning(f"✗ Chunk {i+1} processing failed")
        
        # Merge XML chunks
        logging.info("Merging XML chunks...")
        final_xml = self.merger.merge_chunks(xml_chunks, doc_metadata)
        
        # Save output
        if not output_path:
            input_stem = Path(input_path).stem
            output_path = f"{input_stem}_akn.xml"
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(final_xml)
        
        logging.info(f"✓ Conversion complete! Output saved to: {output_path}")
        
        # Save intermediate results for debugging
        debug_path = Path(output_path).stem + "_debug.json"
        self._save_debug_info(debug_path, chunks, xml_chunks)
        
        return output_path
    
    def _extract_document_metadata(self, text: str) -> Dict:
        """Extract metadata from the document"""
        metadata = {
            'doc_type': 'قانون',
            'title': '',
            'date': '',
            'number': '',
            'uri': ''
        }
        
        # Try to extract title
        title_patterns = [
            r'قانون\s+(.+?)(?:\n|$)',
            r'القانون\s+رقم\s+([0-9-]+)',
        ]
        
        for pattern in title_patterns:
            match = re.search(pattern, text[:500])
            if match:
                metadata['title'] = match.group(0).strip()
                break
        
        # Extract law number
        number_match = re.search(r'(?:القانون\s+)?رقم\s+([0-9-]+)', text[:500])
        if number_match:
            metadata['number'] = number_match.group(1)
        
        # Extract date
        date_match = re.search(r'المؤرخ\s+في\s+(.+?)(?:،|\n)', text[:500])
        if date_match:
            metadata['date'] = date_match.group(1).strip()
        
        # Generate URI
        if metadata['number']:
            # Clean the number for URI
            clean_number = metadata['number'].replace('-', '_')
            metadata['uri'] = f"/akn/dz/act/{clean_number}"
        
        return metadata
    
    def _save_debug_info(self, path: str, chunks: List[LegalChunk], xml_chunks: List[str]):
        """Save debug information for troubleshooting"""
        debug_data = {
            'total_chunks': len(chunks),
            'successful_chunks': len([x for x in xml_chunks if x]),
            'chunks': []
        }
        
        for i, chunk in enumerate(chunks):
            debug_data['chunks'].append({
                'index': i,
                'type': chunk.chunk_type,
                'hierarchy': chunk.hierarchy_path,
                'articles': chunk.article_numbers,
                'lines': f"{chunk.start_line}-{chunk.end_line}",
                'size': len(chunk.content),
                'xml_generated': bool(xml_chunks[i] if i < len(xml_chunks) else False)
            })
        
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(debug_data, f, ensure_ascii=False, indent=2)
        
        logging.info(f"Debug info saved to: {path}")

def main():
    """Main function for command-line usage"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Convert Arabic legal text to Akoma Ntoso XML')
    parser.add_argument('input_file', help='Path to input Arabic legal text file')
    parser.add_argument('-o', '--output', help='Output XML file path (optional)')
    parser.add_argument('--max-chunk-size', type=int, default=3000, 
                       help='Maximum chunk size in characters (default: 3000)')
    
    args = parser.parse_args()
    
    # Create converter and process file
    converter = ArabicToAKNConverter()
    
    try:
        output_path = converter.convert_file(args.input_file, args.output)
        print(f"\n✓ Success! Akoma Ntoso XML saved to: {output_path}")
        
    except Exception as e:
        logging.error(f"Conversion failed: {str(e)}", exc_info=True)
        print(f"\n✗ Error: {str(e)}")
        return 1
    
    return 0

if __name__ == "__main__":
    # Example usage
    converter = ArabicToAKNConverter()
    
    # Convert the uploaded file
    output = converter.convert_file(
        "/path/to/family_law.txt",
        "family_law_akn.xml"
    )
    
    print(f"Conversion complete! Output: {output}")
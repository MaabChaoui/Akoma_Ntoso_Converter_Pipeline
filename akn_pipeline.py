#!/usr/bin/env python3
"""
Modular AKN Pipeline - Step-by-step conversion with manual checkpoints
Allows for inspection and modification at each stage of the conversion process
"""

import os
import sys
import json
import logging
import argparse
import shutil
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional, Tuple
import xml.etree.ElementTree as ET

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('akn_pipeline.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)

# ===================== STEP 1: CHUNKING =====================

class TextChunker:
    """Step 1: Chunk Arabic legal text into manageable pieces"""
    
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
    
    def chunk_text(self, input_file: str, output_dir: str, max_chunk_size: int = 3000) -> Dict:
        """
        Chunk text and save to directory
        
        Args:
            input_file: Path to Arabic text file
            output_dir: Directory to save chunks
            max_chunk_size: Maximum size per chunk in characters
            
        Returns:
            Summary dictionary with chunking statistics
        """
        
        # Create output directory
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        
        # Read input file
        logging.info(f"Reading input file: {input_file}")
        with open(input_file, 'r', encoding='utf-8') as f:
            text = f.read()
            lines = text.split('\n')
        
        # Save original text
        original_path = output_path / "original.txt"
        shutil.copy2(input_file, original_path)
        
        # Perform chunking
        chunks = []
        current_chunk_lines = []
        current_hierarchy = []
        current_articles = []
        chunk_start_line = 0
        
        for i, line in enumerate(lines):
            line_type, identifier = self._identify_line_type(line)
            
            # Update hierarchy tracking
            if line_type in self.hierarchy_patterns:
                # Check if we need to start a new chunk
                if line_type in ['book', 'chapter'] and current_chunk_lines:
                    # Save current chunk
                    chunks.append(self._create_chunk_data(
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
                
                # Check if we should start a new chunk
                current_text = '\n'.join(current_chunk_lines + [line])
                if len(current_text) > max_chunk_size and current_chunk_lines:
                    chunks.append(self._create_chunk_data(
                        current_chunk_lines,
                        current_hierarchy,
                        current_articles[:-1],
                        chunk_start_line,
                        i - 1
                    ))
                    current_chunk_lines = []
                    current_articles = [identifier]
                    chunk_start_line = i
            
            current_chunk_lines.append(line)
            
            # Check size limit
            if len('\n'.join(current_chunk_lines)) > max_chunk_size:
                best_break = self._find_article_boundary(current_chunk_lines)
                if best_break > 0:
                    chunks.append(self._create_chunk_data(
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
            chunks.append(self._create_chunk_data(
                current_chunk_lines,
                current_hierarchy,
                current_articles,
                chunk_start_line,
                len(lines) - 1
            ))
        
        # Save chunks
        chunks_saved = 0
        for i, chunk_data in enumerate(chunks):
            # Save chunk text
            chunk_file = output_path / f"chunk_{i:03d}.txt"
            with open(chunk_file, 'w', encoding='utf-8') as f:
                f.write(chunk_data['content'])
            
            # Save chunk metadata
            meta_file = output_path / f"chunk_{i:03d}_meta.json"
            metadata = {
                'index': i,
                'type': chunk_data['type'],
                'hierarchy': chunk_data['hierarchy'],
                'articles': chunk_data['articles'],
                'start_line': chunk_data['start_line'],
                'end_line': chunk_data['end_line'],
                'size': len(chunk_data['content']),
                'file': chunk_file.name
            }
            with open(meta_file, 'w', encoding='utf-8') as f:
                json.dump(metadata, f, ensure_ascii=False, indent=2)
            
            chunks_saved += 1
            logging.info(f"  Saved chunk {i:03d}: {chunk_data['type']} ({len(chunk_data['content'])} chars)")
        
        # Save summary
        summary = {
            'timestamp': datetime.now().isoformat(),
            'input_file': str(Path(input_file).absolute()),
            'output_dir': str(output_path.absolute()),
            'total_lines': len(lines),
            'total_chunks': len(chunks),
            'max_chunk_size': max_chunk_size,
            'chunks': [
                {
                    'index': i,
                    'type': c['type'],
                    'articles_count': len(c['articles']),
                    'size': len(c['content'])
                } for i, c in enumerate(chunks)
            ]
        }
        
        summary_file = output_path / "chunking_summary.json"
        with open(summary_file, 'w', encoding='utf-8') as f:
            json.dump(summary, f, ensure_ascii=False, indent=2)
        
        # Create README
        readme_file = output_path / "README.txt"
        with open(readme_file, 'w', encoding='utf-8') as f:
            f.write("CHUNKING OUTPUT\n")
            f.write("="*50 + "\n\n")
            f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"Input file: {input_file}\n")
            f.write(f"Total chunks: {len(chunks)}\n\n")
            f.write("Files:\n")
            f.write("- original.txt: Copy of original input\n")
            f.write("- chunk_XXX.txt: Text content of each chunk\n")
            f.write("- chunk_XXX_meta.json: Metadata for each chunk\n")
            f.write("- chunking_summary.json: Overall summary\n\n")
            f.write("Next step: Generate prompts\n")
            f.write(f"Command: python akn_pipeline.py prompts {output_path}\n")
        
        print(f"\n✅ Chunking complete!")
        print(f"   Created {len(chunks)} chunks in: {output_path}")
        print(f"   Review chunks and metadata before proceeding")
        print(f"   Next: python akn_pipeline.py prompts {output_path}")
        
        return summary
    
    def _identify_line_type(self, line: str) -> Tuple[str, Optional[str]]:
        """Identify the type of a line"""
        import re
        line = line.strip()
        
        for level, pattern in self.hierarchy_patterns.items():
            match = re.search(pattern, line)
            if match:
                return level, match.group(1) if match.groups() else None
        
        match = re.search(self.article_pattern, line)
        if match:
            return 'article', match.group(1)
        
        return 'content', None
    
    def _create_chunk_data(self, lines: List[str], hierarchy: List[str], 
                          articles: List[str], start: int, end: int) -> Dict:
        """Create chunk data dictionary"""
        content = '\n'.join(lines)
        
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
        
        return {
            'content': content,
            'type': chunk_type,
            'hierarchy': hierarchy.copy(),
            'articles': articles.copy(),
            'start_line': start,
            'end_line': end
        }
    
    def _find_article_boundary(self, lines: List[str]) -> int:
        """Find the best line to break at"""
        import re
        for i in range(len(lines) - 1, 0, -1):
            if re.search(self.article_pattern, lines[i]):
                return i
        return -1

# ===================== STEP 2: PROMPT GENERATION =====================

class PromptGenerator:
    """Step 2: Generate prompts from chunks"""
    
    def __init__(self):
        self.prompt_template = """You are an expert in converting Arabic legal texts to Akoma Ntoso XML format.

Given the following Arabic legal text chunk, extract and structure it according to the Akoma Ntoso standard.

**Context:**
- Document Type: {doc_type}
- Hierarchy Path: {hierarchy_path}
- Chunk Type: {chunk_type}
- Chunk Index: {chunk_index}

**Text to Convert:**
{text}

**Instructions:**
1. Identify all structural elements (books: الكتاب, chapters: الباب, sections: الفصل, subsections: القسم, subsubsections: القسم الفرعي articles: المادة, etc.)
2. Extract metadata for each article including:
   - Article number (including مكرر variants)
   - Status (معدلة/modified, جديدة/new, ملغاة/repealed, مضافة/added): use <status>
   - Content with proper paragraph and list structure
3. Preserve the exact hierarchical structure
4. Handle cross-references properly
5. Identify and mark definitions, obligations, and rights

**Output Format:**
Provide valid Akoma Ntoso XML for this chunk. Include proper namespacing and structure.
Use these AKN elements appropriately:
- <book>, <chapter>, <section>, <subsection> for hierarchy
- book_x, chp_x, sec_x, chp_x_sec_x, chp_x_sec_x_subsec_x, chp_x_sec_x_subsec_x_subsubsec_x, art_x for the eId's, use cleverly, articles' eId's should only start with art_x
- <article> for articles with proper @eId attributes
- <num> for article numbers (no letters)
- <heading> for headings
- <paragraph> and <list> for content structure
- <ref> for cross-references
- <def> for definitions
- some articles have a title before them, include it in a <heading>
- use ns0 prefixes
- use <fragment> but only when necessary
- output should be valid XML tree with a root

Return ONLY the XML without any additional explanation or markdown formatting."""
    
    def generate_prompts(self, chunks_dir: str, output_dir: str, 
                        doc_metadata: Optional[Dict] = None) -> Dict:
        """
        Generate prompts from chunks
        
        Args:
            chunks_dir: Directory containing chunks
            output_dir: Directory to save prompts
            doc_metadata: Optional document metadata
            
        Returns:
            Summary dictionary
        """
        
        chunks_path = Path(chunks_dir)
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        
        # Load chunking summary
        summary_file = chunks_path / "chunking_summary.json"
        if not summary_file.exists():
            raise FileNotFoundError(f"Chunking summary not found in {chunks_dir}")
        
        with open(summary_file, 'r', encoding='utf-8') as f:
            chunking_summary = json.load(f)
        
        # Extract document metadata if not provided
        if not doc_metadata:
            original_file = chunks_path / "original.txt"
            if original_file.exists():
                doc_metadata = self._extract_metadata(original_file)
            else:
                doc_metadata = {'doc_type': 'قانون', 'title': 'Unknown'}
        
        # Save document metadata
        metadata_file = output_path / "document_metadata.json"
        with open(metadata_file, 'w', encoding='utf-8') as f:
            json.dump(doc_metadata, f, ensure_ascii=False, indent=2)
        
        # Generate prompts for each chunk
        prompts_generated = 0
        prompt_summaries = []
        
        chunk_files = sorted(chunks_path.glob("chunk_*.txt"))
        
        for chunk_file in chunk_files:
            # Extract chunk number
            chunk_num = int(chunk_file.stem.split('_')[1])
            
            # Load chunk content
            with open(chunk_file, 'r', encoding='utf-8') as f:
                chunk_content = f.read()
            
            # Load chunk metadata
            meta_file = chunks_path / f"chunk_{chunk_num:03d}_meta.json"
            if meta_file.exists():
                with open(meta_file, 'r', encoding='utf-8') as f:
                    chunk_meta = json.load(f)
            else:
                chunk_meta = {'type': 'unknown', 'hierarchy': [], 'articles': []}
            
            # Generate prompt
            hierarchy_str = ' > '.join(chunk_meta.get('hierarchy', [])) or 'Root Level'
            
            prompt = self.prompt_template.format(
                doc_type=doc_metadata.get('doc_type', 'قانون'),
                hierarchy_path=hierarchy_str,
                chunk_type=chunk_meta.get('type', 'unknown'),
                chunk_index=chunk_num,
                text=chunk_content
            )
            
            # Add specific instructions based on chunk type
            if chunk_meta.get('type') == 'article':
                prompt += "\n\nFocus on detailed article structure including all paragraphs, lists, and sub-items."
            elif chunk_meta.get('type') in ['book', 'chapter']:
                prompt += "\n\nFocus on the hierarchical structure and any introductory provisions."
            
            # Save prompt
            prompt_file = output_path / f"prompt_{chunk_num:03d}.txt"
            with open(prompt_file, 'w', encoding='utf-8') as f:
                f.write(prompt)
            
            # Save prompt metadata
            prompt_meta = {
                'chunk_index': chunk_num,
                'chunk_type': chunk_meta.get('type'),
                'prompt_length': len(prompt),
                'timestamp': datetime.now().isoformat()
            }
            
            prompt_meta_file = output_path / f"prompt_{chunk_num:03d}_meta.json"
            with open(prompt_meta_file, 'w', encoding='utf-8') as f:
                json.dump(prompt_meta, f, ensure_ascii=False, indent=2)
            
            prompt_summaries.append(prompt_meta)
            prompts_generated += 1
            logging.info(f"  Generated prompt {chunk_num:03d} ({len(prompt)} chars)")
        
        # Save summary
        summary = {
            'timestamp': datetime.now().isoformat(),
            'chunks_dir': str(chunks_path.absolute()),
            'output_dir': str(output_path.absolute()),
            'total_prompts': prompts_generated,
            'document_metadata': doc_metadata,
            'prompts': prompt_summaries
        }
        
        summary_file = output_path / "prompts_summary.json"
        with open(summary_file, 'w', encoding='utf-8') as f:
            json.dump(summary, f, ensure_ascii=False, indent=2)
        
        # Create README
        readme_file = output_path / "README.txt"
        with open(readme_file, 'w', encoding='utf-8') as f:
            f.write("PROMPTS OUTPUT\n")
            f.write("="*50 + "\n\n")
            f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"Source chunks: {chunks_dir}\n")
            f.write(f"Total prompts: {prompts_generated}\n\n")
            f.write("Files:\n")
            f.write("- prompt_XXX.txt: Prompt text for each chunk\n")
            f.write("- prompt_XXX_meta.json: Metadata for each prompt\n")
            f.write("- document_metadata.json: Document-level metadata\n")
            f.write("- prompts_summary.json: Overall summary\n\n")
            f.write("You can now review and edit prompts if needed.\n\n")
            f.write("Next step: Run API calls\n")
            f.write(f"Command: python akn_pipeline.py api {output_path}\n")
        
        print(f"\n✅ Prompt generation complete!")
        print(f"   Generated {prompts_generated} prompts in: {output_path}")
        print(f"   Review and edit prompts if needed")
        print(f"   Next: python akn_pipeline.py api {output_path}")
        
        return summary
    
    def _extract_metadata(self, text_file: Path) -> Dict:
        """Extract metadata from original text"""
        import re
        
        with open(text_file, 'r', encoding='utf-8') as f:
            text = f.read()[:1000]  # First 1000 chars
        
        metadata = {
            'doc_type': 'قانون',
            'title': '',
            'date': '',
            'number': ''
        }
        
        # Try to extract title
        title_patterns = [
            r'قانون\s+(.+?)(?:\n|$)',
            r'القانون\s+رقم\s+([0-9-]+)',
        ]
        
        for pattern in title_patterns:
            match = re.search(pattern, text)
            if match:
                metadata['title'] = match.group(0).strip()
                break
        
        # Extract law number
        number_match = re.search(r'(?:القانون\s+)?رقم\s+([0-9-]+)', text)
        if number_match:
            metadata['number'] = number_match.group(1)
        
        # Extract date
        date_match = re.search(r'المؤرخ\s+في\s+(.+?)(?:،|\n)', text)
        if date_match:
            metadata['date'] = date_match.group(1).strip()
        
        return metadata

# ===================== STEP 3: API PROCESSOR =====================

class APIProcessor:
    """Step 3: Process prompts through Gemini API with validation and retry logic"""
    
    def __init__(self, project_id: str = None, region: str = None):
        # Import here to make it optional
        try:
            import vertexai
            from langchain_google_vertexai import ChatVertexAI
            from langchain_core.messages import HumanMessage
            
            self.vertexai = vertexai
            self.ChatVertexAI = ChatVertexAI
            self.HumanMessage = HumanMessage
            
            # Initialize if credentials provided
            if project_id and region:
                vertexai.init(project=project_id, location=region)
                self.llm = ChatVertexAI(
                    model="gemini-2.5-pro",
                    temperature=0.0,
                    max_output_tokens=8192
                )
                self.initialized = True
                logging.info("✓ Gemini API initialized")
            else:
                self.initialized = False
                logging.warning("API processor created without initialization - dry run mode")
                
        except ImportError:
            self.initialized = False
            logging.warning("Vertex AI libraries not installed - dry run mode only")
    
    def process_prompts(self, prompts_dir: str, output_dir: str, 
                       retry_count: int = 3, dry_run: bool = False) -> Dict:
        """
        Process prompts through API with XML validation and retry logic
        
        Args:
            prompts_dir: Directory containing prompts
            output_dir: Directory to save responses
            retry_count: Number of retries per prompt
            dry_run: If True, skip API calls (for testing)
            
        Returns:
            Summary dictionary
        """
        
        prompts_path = Path(prompts_dir)
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        
        # Create subdirectories for organization
        raw_responses_dir = output_path / "raw_responses"
        errors_dir = output_path / "errors"
        raw_responses_dir.mkdir(exist_ok=True)
        errors_dir.mkdir(exist_ok=True)
        
        # Check initialization
        if not dry_run and not self.initialized:
            raise RuntimeError("API not initialized. Provide project_id and region or use --dry-run")
        
        # Load prompts summary
        summary_file = prompts_path / "prompts_summary.json"
        if not summary_file.exists():
            raise FileNotFoundError(f"Prompts summary not found in {prompts_dir}")
        
        with open(summary_file, 'r', encoding='utf-8') as f:
            prompts_summary = json.load(f)
        
        # Process each prompt
        responses_generated = 0
        partial_success = 0
        failed_prompts = []
        response_summaries = []
        
        prompt_files = sorted(prompts_path.glob("prompt_*.txt"))
        
        for prompt_file in prompt_files:
            # Extract prompt number
            prompt_num = int(prompt_file.stem.split('_')[1])
            
            # Load prompt
            with open(prompt_file, 'r', encoding='utf-8') as f:
                prompt_text = f.read()
            
            logging.info(f"Processing prompt {prompt_num:03d}")
            
            if dry_run:
                # Generate dummy response
                response = f"<article eId='article_{prompt_num}'>\n  <num>المادة {prompt_num}</num>\n  <content>\n    <p>[Dry run - no actual API call]</p>\n  </content>\n</article>"
                status = 'dry_run'
                error = None
                attempts_log = [{'attempt': 1, 'status': 'dry_run'}]
                xml_valid = True
            else:
                # Call API with retries and validation
                response, status, error, attempts_log, xml_valid = self._call_api_with_retry_and_validation(
                    prompt_text, 
                    prompt_num, 
                    retry_count,
                    raw_responses_dir,
                    errors_dir
                )
            
            # Save response
            if response:
                # Save final response
                response_file = output_path / f"response_{prompt_num:03d}.xml"
                with open(response_file, 'w', encoding='utf-8') as f:
                    f.write(response)
                
                # Save response metadata
                response_meta = {
                    'prompt_index': prompt_num,
                    'status': status,
                    'xml_valid': xml_valid,
                    'response_length': len(response),
                    'timestamp': datetime.now().isoformat(),
                    'attempts': attempts_log,
                    'error': error
                }
                
                meta_file = output_path / f"response_{prompt_num:03d}_meta.json"
                with open(meta_file, 'w', encoding='utf-8') as f:
                    json.dump(response_meta, f, ensure_ascii=False, indent=2)
                
                response_summaries.append(response_meta)
                
                if status == 'success':
                    responses_generated += 1
                    logging.info(f"  ✓ Response saved ({len(response)} chars, XML valid)")
                elif status == 'partial_success':
                    partial_success += 1
                    logging.warning(f"  ⚠️  Partial success - XML validation failed but response saved ({len(response)} chars)")
            else:
                # Save error information
                error_data = {
                    'prompt_index': prompt_num,
                    'status': 'failed',
                    'error': error or 'Unknown error',
                    'timestamp': datetime.now().isoformat(),
                    'attempts': attempts_log
                }
                
                error_file = output_path / f"error_{prompt_num:03d}.json"
                with open(error_file, 'w', encoding='utf-8') as f:
                    json.dump(error_data, f, ensure_ascii=False, indent=2)
                
                failed_prompts.append(prompt_num)
                logging.error(f"  ✗ Failed: {error}")
        
        # Save summary
        summary = {
            'timestamp': datetime.now().isoformat(),
            'prompts_dir': str(prompts_path.absolute()),
            'output_dir': str(output_path.absolute()),
            'total_prompts': len(prompt_files),
            'responses_generated': responses_generated,
            'partial_success': partial_success,
            'failed_prompts': failed_prompts,
            'success_rate': (responses_generated / len(prompt_files) * 100) if prompt_files else 0,
            'dry_run': dry_run,
            'responses': response_summaries
        }
        
        summary_file = output_path / "api_summary.json"
        with open(summary_file, 'w', encoding='utf-8') as f:
            json.dump(summary, f, ensure_ascii=False, indent=2)
        
        # Create README
        readme_file = output_path / "README.txt"
        with open(readme_file, 'w', encoding='utf-8') as f:
            f.write("API RESPONSES OUTPUT\n")
            f.write("="*50 + "\n\n")
            f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"Source prompts: {prompts_dir}\n")
            f.write(f"Total responses: {responses_generated}/{len(prompt_files)}\n")
            if partial_success > 0:
                f.write(f"Partial success (XML invalid): {partial_success}\n")
            if failed_prompts:
                f.write(f"Failed prompts: {failed_prompts}\n")
            f.write(f"Success rate: {summary['success_rate']:.1f}%\n")
            f.write(f"Mode: {'DRY RUN' if dry_run else 'LIVE API'}\n\n")
            f.write("Directories:\n")
            f.write("- raw_responses/: Raw API responses for each attempt\n")
            f.write("- errors/: Detailed error logs for failed attempts\n\n")
            f.write("Files:\n")
            f.write("- response_XXX.xml: Final (cleaned) response for each prompt\n")
            f.write("- response_XXX_meta.json: Metadata including validation status\n")
            f.write("- error_XXX.json: Error details for failed prompts\n")
            f.write("- api_summary.json: Overall summary with statistics\n\n")
            if partial_success > 0:
                f.write("⚠️  Some responses have XML validation errors but were saved anyway.\n")
                f.write("   Review these responses manually before merging.\n\n")
            f.write("You can now review and edit responses if needed.\n\n")
            f.write("Next step: Merge XML\n")
            f.write(f"Command: python akn_pipeline.py merge {output_path}\n")
        
        print(f"\n✅ API processing complete!")
        print(f"   Generated {responses_generated}/{len(prompt_files)} valid responses in: {output_path}")
        if partial_success > 0:
            print(f"   ⚠️  Partial success: {partial_success} (XML validation failed)")
        if failed_prompts:
            print(f"   ✗ Failed prompts: {failed_prompts}")
            print(f"   You can retry these individually or edit manually")
        print(f"   Success rate: {summary['success_rate']:.1f}%")
        print(f"   Review and edit responses if needed")
        print(f"   Next: python akn_pipeline.py merge {output_path}")
        
        return summary
    
    def _call_api_with_retry_and_validation(
        self, 
        prompt: str, 
        prompt_num: int,
        retry_count: int,
        raw_responses_dir: Path,
        errors_dir: Path
    ) -> Tuple[Optional[str], str, Optional[str], List[Dict], bool]:
        """
        Call API with retry logic and XML validation
        
        Returns:
            Tuple of (response, status, error, attempts_log, xml_valid)
        """
        import time
        import xml.etree.ElementTree as ET
        import traceback
        
        attempts_log = []
        
        for attempt in range(retry_count):
            attempt_info = {
                'attempt': attempt + 1,
                'timestamp': datetime.now().isoformat(),
                'status': 'processing'
            }
            
            try:
                logging.info(f"  Attempt {attempt + 1}/{retry_count}")
                
                # Call API
                start_time = datetime.now()
                result = self.llm.invoke([self.HumanMessage(content=prompt)])
                end_time = datetime.now()
                
                attempt_info['api_response_time'] = (end_time - start_time).total_seconds()
                
                if result and result.content:
                    raw_response = result.content
                    
                    # Save raw response
                    raw_file = raw_responses_dir / f"response_{prompt_num:03d}_attempt_{attempt + 1}_raw.txt"
                    with open(raw_file, 'w', encoding='utf-8') as f:
                        f.write(f"# Prompt {prompt_num} - Attempt {attempt + 1} - Raw Response\n")
                        f.write(f"# Timestamp: {datetime.now().isoformat()}\n")
                        f.write(f"# Response Time: {attempt_info['api_response_time']:.2f} seconds\n")
                        f.write("# " + "="*60 + "\n\n")
                        f.write(raw_response)
                    
                    # Clean response
                    cleaned_response = self._clean_xml_response(raw_response)
                    
                    # Save cleaned response
                    cleaned_file = raw_responses_dir / f"response_{prompt_num:03d}_attempt_{attempt + 1}_cleaned.xml"
                    with open(cleaned_file, 'w', encoding='utf-8') as f:
                        f.write(cleaned_response)
                    
                    # Validate XML
                    try:
                        ET.fromstring(f"<root>{cleaned_response}</root>")
                        attempt_info['status'] = 'success'
                        attempt_info['xml_valid'] = True
                        attempts_log.append(attempt_info)
                        
                        logging.info(f"  ✅ Valid XML response on attempt {attempt + 1}")
                        return cleaned_response, 'success', None, attempts_log, True
                        
                    except ET.ParseError as e:
                        error_msg = f"XML parsing error: {str(e)}"
                        logging.warning(f"  ⚠️  XML parsing error on attempt {attempt + 1}: {e}")
                        
                        # Save parsing error details
                        error_file = errors_dir / f"prompt_{prompt_num:03d}_attempt_{attempt + 1}_parse_error.txt"
                        with open(error_file, 'w', encoding='utf-8') as f:
                            f.write(f"# XML Parsing Error - Prompt {prompt_num}, Attempt {attempt + 1}\n")
                            f.write(f"# Error: {error_msg}\n")
                            f.write(f"# Timestamp: {datetime.now().isoformat()}\n")
                            f.write("# " + "="*60 + "\n\n")
                            f.write("## Raw Response:\n")
                            f.write(raw_response)
                            f.write("\n\n## Cleaned Response:\n")
                            f.write(cleaned_response)
                        
                        attempt_info['status'] = 'xml_parse_error'
                        attempt_info['error'] = error_msg
                        attempt_info['xml_valid'] = False
                        attempts_log.append(attempt_info)
                        
                        # On last attempt, return response anyway with partial success
                        if attempt == retry_count - 1:
                            logging.warning(f"  ⚠️  Returning response with XML errors after {retry_count} attempts")
                            return cleaned_response, 'partial_success', error_msg, attempts_log, False
                        
                else:
                    error_msg = "No content in API response"
                    attempt_info['status'] = 'empty_response'
                    attempt_info['error'] = error_msg
                    attempts_log.append(attempt_info)
                    logging.warning(f"  ⚠️  Empty response on attempt {attempt + 1}")
                    
            except Exception as e:
                error_msg = str(e)
                logging.error(f"  ✗ API error on attempt {attempt + 1}: {error_msg}")
                
                # Save API error details
                error_file = errors_dir / f"prompt_{prompt_num:03d}_attempt_{attempt + 1}_api_error.txt"
                with open(error_file, 'w', encoding='utf-8') as f:
                    f.write(f"# API Error - Prompt {prompt_num}, Attempt {attempt + 1}\n")
                    f.write(f"# Error Type: {type(e).__name__}\n")
                    f.write(f"# Error Message: {error_msg}\n")
                    f.write(f"# Timestamp: {datetime.now().isoformat()}\n")
                    f.write("# " + "="*60 + "\n\n")
                    f.write("## Prompt that caused the error:\n\n")
                    f.write(prompt)
                    f.write("\n\n## Full error traceback:\n")
                    f.write(traceback.format_exc())
                
                attempt_info['status'] = 'api_error'
                attempt_info['error'] = error_msg
                attempts_log.append(attempt_info)
            
            # Exponential backoff before retry
            if attempt < retry_count - 1:
                sleep_time = 2 ** attempt
                logging.info(f"  Waiting {sleep_time}s before retry...")
                time.sleep(sleep_time)
        
        # All attempts failed
        logging.error(f"  ✗ All {retry_count} attempts failed for prompt {prompt_num}")
        return None, 'failed', 'Max retries exceeded', attempts_log, False
    
    def _clean_xml_response(self, response: str) -> str:
        """Clean XML response from potential formatting issues"""
        import re
        # Remove markdown code blocks if present
        response = re.sub(r'^```xml\s*', '', response)
        response = re.sub(r'^```\s*', '', response)
        response = re.sub(r'\s*```$', '', response)
        return response.strip()
# ===================== STEP 4: XML MERGER =====================

class XMLMerger:
    """Step 4: Merge responses into final AKN XML"""
    
    def __init__(self):
        self.namespaces = {
            'akn': 'http://docs.oasis-open.org/legaldocml/ns/akn/3.0'
        }
    
    def merge_responses(self, responses_dir: str, output_file: str, 
                       metadata_file: Optional[str] = None) -> str:
        """
        Merge responses into final XML
        
        Args:
            responses_dir: Directory containing responses
            output_file: Output XML file path
            metadata_file: Optional metadata file path
            
        Returns:
            Path to generated XML file
        """
        
        responses_path = Path(responses_dir)
        
        # Load API summary
        summary_file = responses_path / "api_summary.json"
        if not summary_file.exists():
            raise FileNotFoundError(f"API summary not found in {responses_dir}")
        
        with open(summary_file, 'r', encoding='utf-8') as f:
            api_summary = json.load(f)
        
        # Load document metadata
        if metadata_file and Path(metadata_file).exists():
            with open(metadata_file, 'r', encoding='utf-8') as f:
                doc_metadata = json.load(f)
        else:
            # Try to find metadata in parent directories
            metadata_search_paths = [
                responses_path / "document_metadata.json",
                responses_path.parent / "document_metadata.json",
                responses_path.parent / "prompts" / "document_metadata.json"
            ]
            
            doc_metadata = None
            for search_path in metadata_search_paths:
                if search_path.exists():
                    with open(search_path, 'r', encoding='utf-8') as f:
                        doc_metadata = json.load(f)
                    break
            
            if not doc_metadata:
                doc_metadata = {'doc_type': 'قانون', 'title': 'Legal Document'}
        
        # Create root AKN structure
        root = self._create_akn_root(doc_metadata)
        
        # Get body element
        body = root.find('.//akn:body', self.namespaces)
        if body is None:
            body = ET.SubElement(root.find('.//akn:act', self.namespaces), 'body')
        
        # Load and merge responses
        response_files = sorted(responses_path.glob("response_*.xml"))
        merged_count = 0
        error_count = 0
        
        for response_file in response_files:
            # Extract response number
            response_num = int(response_file.stem.split('_')[1])
            
            # Load response
            with open(response_file, 'r', encoding='utf-8') as f:
                xml_content = f.read()
            
            # Try to parse and add to body
            try:
                # Wrap in temporary root for parsing
                chunk_root = ET.fromstring(f'<temp xmlns:akn="{self.namespaces["akn"]}">{xml_content}</temp>')
                
                # Add all elements from chunk to body
                for elem in chunk_root:
                    body.append(elem)
                
                merged_count += 1
                logging.info(f"  ✓ Merged response {response_num:03d}")
                
            except ET.ParseError as e:
                # Create error placeholder
                error_elem = ET.SubElement(body, 'section')
                error_elem.set('eId', f'error_response_{response_num}')
                error_elem.set('status', 'merge-error')
                
                heading = ET.SubElement(error_elem, 'heading')
                heading.text = f'خطأ في دمج الاستجابة {response_num}'
                
                error_content = ET.SubElement(error_elem, 'content')
                error_p = ET.SubElement(error_content, 'p')
                error_p.text = f"[Merge error for response {response_num}: {str(e)[:100]}]"
                
                error_count += 1
                logging.error(f"  ✗ Failed to merge response {response_num}: {e}")
        
        # Check for missing responses (from failed API calls)
        if api_summary.get('failed_prompts'):
            for failed_num in api_summary['failed_prompts']:
                error_elem = ET.SubElement(body, 'section')
                error_elem.set('eId', f'missing_response_{failed_num}')
                error_elem.set('status', 'no-response')
                
                heading = ET.SubElement(error_elem, 'heading')
                heading.text = f'قسم مفقود {failed_num}'
                
                error_content = ET.SubElement(error_elem, 'content')
                error_p = ET.SubElement(error_content, 'p')
                error_p.text = f"[No response available for chunk {failed_num} - API call failed]"
        
        # Save final XML
        xml_string = self._prettify_xml(root)
        
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(xml_string)
        
        # Save merge summary
        merge_summary = {
            'timestamp': datetime.now().isoformat(),
            'responses_dir': str(responses_path.absolute()),
            'output_file': str(output_path.absolute()),
            'total_responses': len(response_files),
            'merged_successfully': merged_count,
            'merge_errors': error_count,
            'missing_responses': len(api_summary.get('failed_prompts', [])),
            'document_metadata': doc_metadata
        }
        
        summary_file = output_path.parent / "merge_summary.json"
        with open(summary_file, 'w', encoding='utf-8') as f:
            json.dump(merge_summary, f, ensure_ascii=False, indent=2)
        
        # Create final README
        readme_file = output_path.parent / "README_FINAL.txt"
        with open(readme_file, 'w', encoding='utf-8') as f:
            f.write("FINAL AKN XML OUTPUT\n")
            f.write("="*50 + "\n\n")
            f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"Output file: {output_file}\n")
            f.write(f"Responses merged: {merged_count}/{len(response_files)}\n")
            if error_count > 0:
                f.write(f"Merge errors: {error_count}\n")
            if api_summary.get('failed_prompts'):
                f.write(f"Missing responses: {len(api_summary['failed_prompts'])}\n")
            f.write("\n")
            f.write("The conversion is complete!\n")
            f.write("Review the XML file and fix any error sections manually if needed.\n")
        
        print(f"\n✅ XML merge complete!")
        print(f"   Final XML: {output_path}")
        print(f"   Merged {merged_count}/{len(response_files)} responses")
        if error_count > 0:
            print(f"   ⚠️  {error_count} responses had merge errors")
        if api_summary.get('failed_prompts'):
            print(f"   ⚠️  {len(api_summary['failed_prompts'])} responses missing (API failures)")
        print(f"\n🎉 Conversion pipeline complete!")
        
        return str(output_path)
    
    def _create_akn_root(self, metadata: Dict) -> ET.Element:
        """Create root AKN structure"""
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
        uri.set('value', metadata.get('uri', '/akn/dz/act/legal-document'))
        
        if metadata.get('date'):
            date_elem = ET.SubElement(work, f'{{{akn_ns}}}FRBRdate')
            date_elem.set('date', metadata.get('date'))
            date_elem.set('name', 'enactment')
        
        # Expression
        expression = ET.SubElement(identification, f'{{{akn_ns}}}FRBRExpression')
        expr_uri = ET.SubElement(expression, f'{{{akn_ns}}}FRBRuri')
        expr_uri.set('value', metadata.get('uri', '/akn/dz/act/legal-document') + '/ara@')
        
        language = ET.SubElement(expression, f'{{{akn_ns}}}FRBRlanguage')
        language.set('language', 'ara')
        
        # Add preface if title exists
        if metadata.get('title'):
            preface = ET.SubElement(act, f'{{{akn_ns}}}preface')
            doc_title = ET.SubElement(preface, f'{{{akn_ns}}}docTitle')
            doc_title.text = metadata['title']
        
        # Add body
        ET.SubElement(act, f'{{{akn_ns}}}body')
        
        return root
    
    def _prettify_xml(self, elem: ET.Element) -> str:
        """Pretty print XML"""
        from xml.dom import minidom
        
        rough_string = ET.tostring(elem, encoding='unicode')
        reparsed = minidom.parseString(rough_string)
        
        pretty_xml = reparsed.toprettyxml(indent="  ")
        
        # Remove extra blank lines
        lines = pretty_xml.split('\n')
        lines = [line for line in lines if line.strip()]
        
        return '\n'.join(lines)

# ===================== MAIN CLI =====================

def main():
    """Main command-line interface"""
    
    parser = argparse.ArgumentParser(
        description='Modular AKN Pipeline - Step-by-step conversion',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Pipeline Steps:
1. chunk   - Split text into manageable chunks
2. prompts - Generate prompts from chunks  
3. api     - Process prompts through Gemini API
4. merge   - Merge responses into final XML

Examples:
  # Step 1: Chunk the text
  python akn_pipeline.py chunk family_law.txt ./chunks --max-size 3000
  
  # Step 2: Generate prompts
  python akn_pipeline.py prompts ./chunks ./prompts
  
  # Step 3: Run API calls
  python akn_pipeline.py api ./prompts ./responses --project-id YOUR_PROJECT
  
  # Step 4: Merge into final XML
  python akn_pipeline.py merge ./responses family_law_akn.xml
  
  # Run all steps (end-to-end)
  python akn_pipeline.py all family_law.txt family_law_akn.xml --project-id YOUR_PROJECT
        """
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Pipeline step to run')
    
    # Chunk command
    chunk_parser = subparsers.add_parser('chunk', help='Step 1: Chunk text')
    chunk_parser.add_argument('input_file', help='Input Arabic text file')
    chunk_parser.add_argument('output_dir', help='Output directory for chunks')
    chunk_parser.add_argument('--max-size', type=int, default=3000,
                             help='Maximum chunk size in characters (default: 3000)')
    
    # Prompts command
    prompts_parser = subparsers.add_parser('prompts', help='Step 2: Generate prompts')
    prompts_parser.add_argument('chunks_dir', help='Directory containing chunks')
    prompts_parser.add_argument('output_dir', help='Output directory for prompts')
    prompts_parser.add_argument('--metadata', help='Optional metadata JSON file')
    
    # API command
    api_parser = subparsers.add_parser('api', help='Step 3: Process through API')
    api_parser.add_argument('prompts_dir', help='Directory containing prompts')
    api_parser.add_argument('output_dir', help='Output directory for responses')
    api_parser.add_argument('--project-id', help='Google Cloud project ID')
    api_parser.add_argument('--region', default='us-central1', help='Google Cloud region')
    api_parser.add_argument('--retry', type=int, default=3, help='Retry count per prompt')
    api_parser.add_argument('--dry-run', action='store_true', 
                           help='Generate dummy responses without API calls')
    
    # Merge command
    merge_parser = subparsers.add_parser('merge', help='Step 4: Merge responses')
    merge_parser.add_argument('responses_dir', help='Directory containing responses')
    merge_parser.add_argument('output_file', help='Output XML file')
    merge_parser.add_argument('--metadata', help='Optional metadata JSON file')
    
    # All command (end-to-end)
    all_parser = subparsers.add_parser('all', help='Run complete pipeline')
    all_parser.add_argument('input_file', help='Input Arabic text file')
    all_parser.add_argument('output_file', help='Output XML file')
    all_parser.add_argument('--project-id', help='Google Cloud project ID')
    all_parser.add_argument('--region', default='us-central1', help='Google Cloud region')
    all_parser.add_argument('--work-dir', default='./akn_work',
                          help='Working directory for intermediate files')
    all_parser.add_argument('--max-chunk-size', type=int, default=3000,
                          help='Maximum chunk size in characters')
    all_parser.add_argument('--dry-run', action='store_true',
                          help='Skip actual API calls')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    try:
        if args.command == 'chunk':
            chunker = TextChunker()
            chunker.chunk_text(args.input_file, args.output_dir, args.max_size)
            
        elif args.command == 'prompts':
            generator = PromptGenerator()
            metadata = None
            if args.metadata:
                with open(args.metadata, 'r', encoding='utf-8') as f:
                    metadata = json.load(f)
            generator.generate_prompts(args.chunks_dir, args.output_dir, metadata)
            
        elif args.command == 'api':
            processor = APIProcessor(args.project_id, args.region)
            processor.process_prompts(args.prompts_dir, args.output_dir, 
                                    args.retry, args.dry_run)
            
        elif args.command == 'merge':
            merger = XMLMerger()
            merger.merge_responses(args.responses_dir, args.output_file, args.metadata)
            
        elif args.command == 'all':
            # Run complete pipeline
            work_dir = Path(args.work_dir)
            work_dir.mkdir(parents=True, exist_ok=True)
            
            print("="*60)
            print("RUNNING COMPLETE PIPELINE")
            print("="*60)
            
            # Step 1: Chunk
            print("\n[1/4] Chunking text...")
            chunker = TextChunker()
            chunks_dir = work_dir / "chunks"
            chunker.chunk_text(args.input_file, str(chunks_dir), args.max_chunk_size)
            
            # Step 2: Prompts
            print("\n[2/4] Generating prompts...")
            generator = PromptGenerator()
            prompts_dir = work_dir / "prompts"
            generator.generate_prompts(str(chunks_dir), str(prompts_dir))
            
            # Step 3: API
            print("\n[3/4] Processing through API...")
            processor = APIProcessor(args.project_id, args.region)
            responses_dir = work_dir / "responses"
            processor.process_prompts(str(prompts_dir), str(responses_dir), 
                                    dry_run=args.dry_run)
            
            # Step 4: Merge
            print("\n[4/4] Merging responses...")
            merger = XMLMerger()
            merger.merge_responses(str(responses_dir), args.output_file)
            
            print("\n" + "="*60)
            print("PIPELINE COMPLETE!")
            print("="*60)
            print(f"Output: {args.output_file}")
            print(f"Working files: {work_dir}")
    
    except Exception as e:
        print(f"\n❌ Error: {str(e)}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
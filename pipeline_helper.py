#!/usr/bin/env python3
"""
AKN Pipeline Helper - Utilities and convenience functions for the modular pipeline
Provides easy commands for common operations and quality checks
"""

import os
import sys
import json
import argparse
import shutil
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional
import xml.etree.ElementTree as ET

class PipelineHelper:
    """Helper utilities for the AKN pipeline"""
    
    def __init__(self):
        self.work_dir = Path("./akn_work")
    
    def status(self, work_dir: str = None) -> Dict:
        """Check the status of a pipeline run"""
        work_path = Path(work_dir) if work_dir else self.work_dir
        
        if not work_path.exists():
            print(f"❌ Work directory not found: {work_path}")
            return {}
        
        status = {
            'work_dir': str(work_path),
            'steps': {}
        }
        
        # Check chunks
        chunks_dir = work_path / "chunks"
        if chunks_dir.exists():
            summary_file = chunks_dir / "chunking_summary.json"
            if summary_file.exists():
                with open(summary_file, 'r') as f:
                    summary = json.load(f)
                    status['steps']['chunks'] = {
                        'completed': True,
                        'timestamp': summary['timestamp'],
                        'total_chunks': summary['total_chunks']
                    }
            else:
                status['steps']['chunks'] = {'completed': False}
        else:
            status['steps']['chunks'] = {'completed': False}
        
        # Check prompts
        prompts_dir = work_path / "prompts"
        if prompts_dir.exists():
            summary_file = prompts_dir / "prompts_summary.json"
            if summary_file.exists():
                with open(summary_file, 'r') as f:
                    summary = json.load(f)
                    status['steps']['prompts'] = {
                        'completed': True,
                        'timestamp': summary['timestamp'],
                        'total_prompts': summary['total_prompts']
                    }
            else:
                status['steps']['prompts'] = {'completed': False}
        else:
            status['steps']['prompts'] = {'completed': False}
        
        # Check API responses
        responses_dir = work_path / "responses"
        if responses_dir.exists():
            summary_file = responses_dir / "api_summary.json"
            if summary_file.exists():
                with open(summary_file, 'r') as f:
                    summary = json.load(f)
                    status['steps']['api'] = {
                        'completed': True,
                        'timestamp': summary['timestamp'],
                        'responses_generated': summary['responses_generated'],
                        'total_prompts': summary['total_prompts'],
                        'failed_prompts': summary.get('failed_prompts', [])
                    }
            else:
                status['steps']['api'] = {'completed': False}
        else:
            status['steps']['api'] = {'completed': False}
        
        # Print status
        print("\n" + "="*60)
        print(f"PIPELINE STATUS: {work_path}")
        print("="*60)
        
        for step_name, step_info in status['steps'].items():
            if step_info.get('completed'):
                print(f"\n✅ {step_name.upper()}")
                print(f"   Timestamp: {step_info.get('timestamp', 'N/A')}")
                
                if step_name == 'chunks':
                    print(f"   Total chunks: {step_info.get('total_chunks', 0)}")
                elif step_name == 'prompts':
                    print(f"   Total prompts: {step_info.get('total_prompts', 0)}")
                elif step_name == 'api':
                    total = step_info.get('total_prompts', 0)
                    success = step_info.get('responses_generated', 0)
                    failed = len(step_info.get('failed_prompts', []))
                    print(f"   Responses: {success}/{total}")
                    if failed > 0:
                        print(f"   Failed: {step_info['failed_prompts']}")
            else:
                print(f"\n⏸️  {step_name.upper()} - Not completed")
        
        # Suggest next step
        print("\n" + "-"*40)
        if not status['steps']['chunks'].get('completed'):
            print("Next step: python akn_pipeline.py chunk <input_file> ./akn_work/chunks")
        elif not status['steps']['prompts'].get('completed'):
            print("Next step: python akn_pipeline.py prompts ./akn_work/chunks ./akn_work/prompts")
        elif not status['steps']['api'].get('completed'):
            print("Next step: python akn_pipeline.py api ./akn_work/prompts ./akn_work/responses")
        elif status['steps']['api'].get('failed_prompts'):
            print("Some API calls failed. You can:")
            print("  1. Retry failed prompts: python pipeline_helper.py retry-failed ./akn_work")
            print("  2. Edit responses manually and proceed to merge")
            print("Next step: python akn_pipeline.py merge ./akn_work/responses output.xml")
        else:
            print("All steps completed! Ready to merge:")
            print("Next step: python akn_pipeline.py merge ./akn_work/responses output.xml")
        
        return status
    
    def retry_failed(self, work_dir: str = None, project_id: str = None, region: str = "us-central1"):
        """Retry failed API calls"""
        work_path = Path(work_dir) if work_dir else self.work_dir
        responses_dir = work_path / "responses"
        prompts_dir = work_path / "prompts"
        
        # Load API summary
        summary_file = responses_dir / "api_summary.json"
        if not summary_file.exists():
            print("❌ API summary not found. Run API step first.")
            return
        
        with open(summary_file, 'r') as f:
            api_summary = json.load(f)
        
        failed_prompts = api_summary.get('failed_prompts', [])
        
        if not failed_prompts:
            print("✅ No failed prompts to retry!")
            return
        
        print(f"\n🔄 Retrying {len(failed_prompts)} failed prompts: {failed_prompts}")
        
        # Import API processor
        from akn_pipeline import APIProcessor
        
        processor = APIProcessor(project_id, region)
        
        if not processor.initialized:
            print("❌ API not initialized. Provide --project-id")
            return
        
        retry_count = 0
        for prompt_num in failed_prompts:
            prompt_file = prompts_dir / f"prompt_{prompt_num:03d}.txt"
            
            if not prompt_file.exists():
                print(f"⚠️  Prompt file not found: {prompt_file}")
                continue
            
            with open(prompt_file, 'r') as f:
                prompt_text = f.read()
            
            print(f"\nRetrying prompt {prompt_num:03d}...")
            
            response, status, error = processor._call_api_with_retry(prompt_text, 3)
            
            if response:
                # Save response
                response_file = responses_dir / f"response_{prompt_num:03d}.xml"
                with open(response_file, 'w') as f:
                    f.write(response)
                
                # Update metadata
                meta_file = responses_dir / f"response_{prompt_num:03d}_meta.json"
                with open(meta_file, 'w') as f:
                    json.dump({
                        'prompt_index': prompt_num,
                        'status': 'retry_success',
                        'response_length': len(response),
                        'timestamp': datetime.now().isoformat()
                    }, f, indent=2)
                
                print(f"  ✅ Success! Response saved.")
                retry_count += 1
            else:
                print(f"  ❌ Still failing: {error}")
        
        # Update API summary
        if retry_count > 0:
            api_summary['failed_prompts'] = [p for p in failed_prompts 
                                            if not (responses_dir / f"response_{p:03d}.xml").exists()]
            api_summary['responses_generated'] += retry_count
            api_summary['last_retry'] = datetime.now().isoformat()
            
            with open(summary_file, 'w') as f:
                json.dump(api_summary, f, indent=2)
            
            print(f"\n✅ Retry complete! {retry_count}/{len(failed_prompts)} succeeded.")
        else:
            print("\n❌ No prompts were successfully retried.")
    
    def validate_responses(self, work_dir: str = None):
        """Validate XML responses"""
        work_path = Path(work_dir) if work_dir else self.work_dir
        responses_dir = work_path / "responses"
        
        if not responses_dir.exists():
            print("❌ Responses directory not found")
            return
        
        response_files = sorted(responses_dir.glob("response_*.xml"))
        
        if not response_files:
            print("❌ No response files found")
            return
        
        print(f"\n🔍 Validating {len(response_files)} responses...")
        print("-"*40)
        
        valid_count = 0
        invalid_responses = []
        empty_responses = []
        
        for response_file in response_files:
            response_num = int(response_file.stem.split('_')[1])
            
            with open(response_file, 'r') as f:
                content = f.read()
            
            # Check if empty
            if not content.strip():
                empty_responses.append(response_num)
                continue
            
            # Try to parse XML
            try:
                root = ET.fromstring(f"<root>{content}</root>")
                
                # Check for content
                elements = root.findall('.//*')
                if len(elements) < 2:
                    invalid_responses.append((response_num, "Too few elements"))
                else:
                    valid_count += 1
                    
            except ET.ParseError as e:
                invalid_responses.append((response_num, str(e)[:50]))
        
        # Print results
        print(f"\n📊 Validation Results:")
        print(f"   ✅ Valid: {valid_count}/{len(response_files)}")
        
        if empty_responses:
            print(f"   📭 Empty: {len(empty_responses)} responses")
            print(f"      {empty_responses[:10]}{'...' if len(empty_responses) > 10 else ''}")
        
        if invalid_responses:
            print(f"   ❌ Invalid: {len(invalid_responses)} responses")
            for resp_num, error in invalid_responses[:5]:
                print(f"      Response {resp_num:03d}: {error}")
            if len(invalid_responses) > 5:
                print(f"      ... and {len(invalid_responses) - 5} more")
        
        if valid_count == len(response_files):
            print("\n✅ All responses are valid! Ready to merge.")
        elif valid_count > 0:
            print(f"\n⚠️  Some responses have issues. You can:")
            print("   1. Edit invalid responses manually")
            print("   2. Retry failed responses")
            print("   3. Proceed to merge (will create error placeholders)")
    
    def edit_prompt(self, work_dir: str, prompt_num: int):
        """Open a prompt for editing"""
        work_path = Path(work_dir) if work_dir else self.work_dir
        prompts_dir = work_path / "prompts"
        
        prompt_file = prompts_dir / f"prompt_{prompt_num:03d}.txt"
        
        if not prompt_file.exists():
            print(f"❌ Prompt file not found: {prompt_file}")
            return
        
        # Try to open with system editor
        import platform
        import subprocess
        
        system = platform.system()
        
        try:
            if system == "Darwin":  # macOS
                subprocess.call(["open", "-t", str(prompt_file)])
            elif system == "Linux":
                editor = os.environ.get('EDITOR', 'nano')
                subprocess.call([editor, str(prompt_file)])
            elif system == "Windows":
                subprocess.call(["notepad", str(prompt_file)])
            else:
                print(f"📝 Edit manually: {prompt_file}")
        except Exception as e:
            print(f"📝 Edit manually: {prompt_file}")
            print(f"   Error opening editor: {e}")
    
    def export_for_manual(self, work_dir: str = None, export_dir: str = None):
        """Export prompts for manual processing"""
        work_path = Path(work_dir) if work_dir else self.work_dir
        prompts_dir = work_path / "prompts"
        
        if not prompts_dir.exists():
            print("❌ Prompts directory not found")
            return
        
        export_path = Path(export_dir) if export_dir else Path("./manual_processing")
        export_path.mkdir(parents=True, exist_ok=True)
        
        # Copy prompts
        prompts_export = export_path / "prompts"
        if prompts_export.exists():
            shutil.rmtree(prompts_export)
        shutil.copytree(prompts_dir, prompts_export)
        
        # Create response templates
        responses_export = export_path / "responses"
        responses_export.mkdir(exist_ok=True)
        
        prompt_files = sorted(prompts_export.glob("prompt_*.txt"))
        
        for prompt_file in prompt_files:
            prompt_num = int(prompt_file.stem.split('_')[1])
            
            response_file = responses_export / f"response_{prompt_num:03d}.xml"
            with open(response_file, 'w') as f:
                f.write(f"<!-- Response for prompt {prompt_num:03d} -->\n")
                f.write("<!-- Paste your XML response here -->\n\n")
        
        # Create instructions
        instructions_file = export_path / "INSTRUCTIONS.txt"
        with open(instructions_file, 'w') as f:
            f.write("MANUAL PROCESSING INSTRUCTIONS\n")
            f.write("="*50 + "\n\n")
            f.write("1. Each prompt is in prompts/prompt_XXX.txt\n")
            f.write("2. Process each prompt through your preferred method\n")
            f.write("3. Save the XML response in responses/response_XXX.xml\n")
            f.write("4. Keep the file naming consistent (same XXX number)\n")
            f.write("5. When done, copy responses back to work directory:\n")
            f.write(f"   cp -r responses/* {work_path}/responses/\n")
            f.write("6. Then run merge:\n")
            f.write("   python akn_pipeline.py merge ./akn_work/responses output.xml\n")
        
        print(f"\n✅ Exported for manual processing: {export_path}")
        print(f"   Prompts: {len(prompt_files)} files")
        print(f"   Response templates created")
        print(f"   Read INSTRUCTIONS.txt for next steps")
    
    def cleanup(self, work_dir: str = None, keep_final: bool = True):
        """Clean up work directory"""
        work_path = Path(work_dir) if work_dir else self.work_dir
        
        if not work_path.exists():
            print(f"❌ Work directory not found: {work_path}")
            return
        
        print(f"\n🧹 Cleaning up: {work_path}")
        
        if keep_final:
            # Keep only essential files
            keep_files = [
                "*/chunking_summary.json",
                "*/prompts_summary.json",
                "*/api_summary.json",
                "*/merge_summary.json",
                "*/README*.txt"
            ]
            
            print("   Keeping summary files only...")
            
            # Remove individual files but keep summaries
            for subdir in work_path.iterdir():
                if subdir.is_dir():
                    for file in subdir.iterdir():
                        if file.is_file():
                            keep = False
                            for pattern in keep_files:
                                if file.name in pattern or pattern.split('/')[-1] == file.name:
                                    keep = True
                                    break
                            if not keep:
                                file.unlink()
        else:
            # Remove everything
            print("   Removing all work files...")
            shutil.rmtree(work_path)
            print("✅ Work directory removed")
            return
        
        print("✅ Cleanup complete")
    
    def quick_test(self, sample_text: str = None):
        """Run a quick test with sample text"""
        if not sample_text:
            sample_text = """القانون رقم 84-11 المؤرخ في 9 يونيو سنة 1984
المتضمن قانون الأسرة

الكتاب الأول
الزواج

الباب الأول
الخطبة والزواج

المادة 1 : الزواج هو عقد رضائي يتم بين رجل وامرأة على الوجه الشرعي.

المادة 2 : (معدلة) الخطبة وعد بالزواج.
يجوز للطرفين العدول عن الخطبة."""
        
        # Create test file
        test_file = Path("test_sample.txt")
        with open(test_file, 'w', encoding='utf-8') as f:
            f.write(sample_text)
        
        print("\n🧪 Running quick test...")
        print("-"*40)
        
        # Run pipeline in dry-run mode
        test_dir = Path("./test_work")
        
        try:
            from akn_pipeline import TextChunker, PromptGenerator, APIProcessor, XMLMerger
            
            # Chunk
            print("1. Chunking...")
            chunker = TextChunker()
            chunks_dir = test_dir / "chunks"
            chunker.chunk_text(str(test_file), str(chunks_dir), max_chunk_size=500)
            
            # Generate prompts
            print("2. Generating prompts...")
            generator = PromptGenerator()
            prompts_dir = test_dir / "prompts"
            generator.generate_prompts(str(chunks_dir), str(prompts_dir))
            
            # Dry run API
            print("3. Simulating API calls (dry run)...")
            processor = APIProcessor()
            responses_dir = test_dir / "responses"
            processor.process_prompts(str(prompts_dir), str(responses_dir), dry_run=True)
            
            # Merge
            print("4. Merging...")
            merger = XMLMerger()
            output_file = test_dir / "test_output.xml"
            merger.merge_responses(str(responses_dir), str(output_file))
            
            print("\n✅ Test complete!")
            print(f"   Output: {output_file}")
            print(f"   Work files: {test_dir}")
            
            # Show sample of output
            if output_file.exists():
                with open(output_file, 'r') as f:
                    content = f.read()
                    print("\n📄 Sample output (first 500 chars):")
                    print("-"*40)
                    print(content[:500])
                    print("...")
            
        finally:
            # Cleanup
            test_file.unlink()
            if test_dir.exists():
                shutil.rmtree(test_dir)

def main():
    """Main CLI for pipeline helper"""
    
    parser = argparse.ArgumentParser(
        description='AKN Pipeline Helper - Utilities for the modular pipeline',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Check pipeline status
  python pipeline_helper.py status
  
  # Retry failed API calls
  python pipeline_helper.py retry-failed --project-id YOUR_PROJECT
  
  # Validate responses
  python pipeline_helper.py validate
  
  # Export for manual processing
  python pipeline_helper.py export-manual
  
  # Run quick test
  python pipeline_helper.py test
        """
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Command to run')
    
    # Status command
    status_parser = subparsers.add_parser('status', help='Check pipeline status')
    status_parser.add_argument('--work-dir', default='./akn_work',
                             help='Work directory path')
    
    # Retry failed command
    retry_parser = subparsers.add_parser('retry-failed', help='Retry failed API calls')
    retry_parser.add_argument('--work-dir', default='./akn_work',
                            help='Work directory path')
    retry_parser.add_argument('--project-id', help='Google Cloud project ID')
    retry_parser.add_argument('--region', default='us-central1',
                            help='Google Cloud region')
    
    # Validate command
    validate_parser = subparsers.add_parser('validate', help='Validate responses')
    validate_parser.add_argument('--work-dir', default='./akn_work',
                               help='Work directory path')
    
    # Edit prompt command
    edit_parser = subparsers.add_parser('edit-prompt', help='Edit a specific prompt')
    edit_parser.add_argument('prompt_num', type=int, help='Prompt number to edit')
    edit_parser.add_argument('--work-dir', default='./akn_work',
                           help='Work directory path')
    
    # Export manual command
    export_parser = subparsers.add_parser('export-manual', 
                                         help='Export for manual processing')
    export_parser.add_argument('--work-dir', default='./akn_work',
                             help='Work directory path')
    export_parser.add_argument('--export-dir', default='./manual_processing',
                             help='Export directory')
    
    # Cleanup command
    cleanup_parser = subparsers.add_parser('cleanup', help='Clean up work directory')
    cleanup_parser.add_argument('--work-dir', default='./akn_work',
                              help='Work directory path')
    cleanup_parser.add_argument('--full', action='store_true',
                              help='Remove everything (default: keep summaries)')
    
    # Test command
    test_parser = subparsers.add_parser('test', help='Run quick test')
    test_parser.add_argument('--sample', help='Custom sample text file')
    
    args = parser.parse_args()
    
    helper = PipelineHelper()
    
    if not args.command:
        # Default to status
        helper.status()
        return
    
    try:
        if args.command == 'status':
            helper.status(args.work_dir)
            
        elif args.command == 'retry-failed':
            helper.retry_failed(args.work_dir, args.project_id, args.region)
            
        elif args.command == 'validate':
            helper.validate_responses(args.work_dir)
            
        elif args.command == 'edit-prompt':
            helper.edit_prompt(args.work_dir, args.prompt_num)
            
        elif args.command == 'export-manual':
            helper.export_for_manual(args.work_dir, args.export_dir)
            
        elif args.command == 'cleanup':
            helper.cleanup(args.work_dir, not args.full)
            
        elif args.command == 'test':
            sample = None
            if args.sample:
                with open(args.sample, 'r', encoding='utf-8') as f:
                    sample = f.read()
            helper.quick_test(sample)
    
    except Exception as e:
        print(f"\n❌ Error: {str(e)}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
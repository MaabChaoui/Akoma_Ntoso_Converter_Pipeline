import re
import sys
from typing import Dict, List, Optional, Any

# A mapping for Arabic ordinal numbers (first, second, etc.) to integers.
# This handles "المادة الأولى" (Article the First).
ARABIC_ORDINAL_MAP = {
    'الأولى': 1, 'الأول': 1,
    'الثانية': 2, 'الثاني': 2,
    'الثالثة': 3, 'الثالث': 3,
    'الرابعة': 4, 'الرابع': 4,
    'الخامسة': 5, 'الخامس': 5,
    'السادسة': 6, 'السادس': 6,
    'السابعة': 7, 'السابع': 7,
    'الثامنة': 8, 'الثامن': 8,
    'التاسعة': 9, 'التاسع': 9,
    'العاشرة': 10, 'العاشر': 10,
    'الحادي عشر' : 11
    # Add more if your document goes higher with ordinals
}

# Define the regular expressions for each hierarchical level.
# We look for the keyword at the beginning of a line.
HIERARCHY_RE = {
    "book": re.compile(r"^الكتاب\s+([\u0600-\u06FF\s]+)"),       # e.g., الكتاب الأول
    "chapter": re.compile(r"^الباب\s+([\u0600-\u06FF\s]+)"),      # e.g., الباب الأول
    "section": re.compile(r"^الفصل\s+([\u0600-\u06FF\s]+)"),      # e.g., الفصل الأول
    "subsection": re.compile(r"^القسم\s+([\u0600-\u06FF\s]+)"),   # e.g., القسم الأول
    "article": re.compile(r"^المادة\s+([\u0600-\u06FF\d]+)"), # e.g., المادة الأولى or المادة 2
}

def parse_article_number(num_str: str) -> Optional[int]:
    """
    Converts an article number string (e.g., "الأولى" or "2") into an integer.
    Returns None if the string is not a recognized number.
    """
    num_str = num_str.strip()
    
    # Check if it's an Arabic ordinal (e.g., "الأولى")
    if num_str in ARABIC_ORDINAL_MAP:
        return ARABIC_ORDINAL_MAP[num_str]
    
    # Try to parse it as a standard integer (e.g., "2")
    try:
        return int(num_str)
    except ValueError:
        # This will skip invalid "numbers" like "75-8" from the preamble
        return None

def parse_document(text_content: str) -> List[Dict[str, Any]]:
    """
    Parses the full text of the legal document into a hierarchical tree.
    """
    lines = text_content.split('\n')
    
    structure_root = []  # This will hold the list of Books
    
    # These pointers track our current position in the hierarchy
    current_book = None
    current_chapter = None
    current_section = None
    current_subsection = None
    
    for line in lines:
        line = line.strip()
        if not line:
            continue

        # Check for Book
        match = HIERARCHY_RE["book"].match(line)
        if match:
            title = f"الكتاب {match.group(1).strip()}"
            current_book = {
                "title": title,
                "children": [],
                "start_article": None,
                "end_article": None
            }
            structure_root.append(current_book)
            # Reset all lower levels
            current_chapter = None
            current_section = None
            current_subsection = None
            continue

        # Check for Chapter
        match = HIERARCHY_RE["chapter"].match(line)
        if match and current_book:
            title = f"الباب {match.group(1).strip()}"
            current_chapter = {
                "title": title,
                "children": [],
                "start_article": None,
                "end_article": None
            }
            current_book["children"].append(current_chapter)
            # Reset lower levels
            current_section = None
            current_subsection = None
            continue

        # Check for Section
        match = HIERARCHY_RE["section"].match(line)
        if match and current_chapter:
            title = f"الفصل {match.group(1).strip()}"
            current_section = {
                "title": title,
                "children": [],
                "start_article": None,
                "end_article": None
            }
            current_chapter["children"].append(current_section)
            # Reset lower levels
            current_subsection = None
            continue

        # Check for Subsection
        match = HIERARCHY_RE["subsection"].match(line)
        if match and current_section:
            title = f"القسم {match.group(1).strip()}"
            current_subsection = {
                "title": title,
                "children": [],
                "start_article": None,
                "end_article": None
            }
            current_section["children"].append(current_subsection)
            continue
            
        # Check for Article
        match = HIERARCHY_RE["article"].match(line)
        if match:
            article_num = parse_article_number(match.group(1))
            
            if article_num is None:
                continue # Skip unparseable article numbers

            # Find the most specific container this article belongs to
            container = None
            if current_subsection:
                container = current_subsection
            elif current_section:
                container = current_section
            elif current_chapter:
                container = current_chapter
            elif current_book:
                container = current_book
            
            # Update the article range for that container
            if container:
                if container["start_article"] is None:
                    container["start_article"] = article_num
                # Always update the end article
                container["end_article"] = article_num
                
    return structure_root

def format_hierarchy(node: Dict[str, Any], indent_level: int = 0) -> str:
    """
    Recursively formats the parsed structure into the desired string output.
    """
    indent = "  " * indent_level
    # Add "--> " prefix for all levels except the top (Book)
    prefix = "--> " if indent_level > 0 else ""
    
    output = f"{indent}{prefix}{node['title']}:\n"
    
    child_indent = "  " * (indent_level + 1)
    
    # Print the article range (if any) found directly under this node
    if node["start_article"] is not None:
        if node["start_article"] == node["end_article"]:
            output += f"{child_indent}--> المادة {node['start_article']}\n"
        else:
            output += f"{child_indent}--> المواد من {node['start_article']} إلى {node['end_article']}\n"
            
    # Recursively print all children (sub-containers)
    for child in node["children"]:
        output += format_hierarchy(child, indent_level + 1)
        
    return output

def main():
    """
    Main function to run the script.
    """
    if len(sys.argv) < 2:
        print("Usage: python hierarchy.py <path_to_your_file.txt>", file=sys.stderr)
        # As a fallback, use the example text if no file is provided
        print("\n--- No file provided, running with built-in example: ---", file=sys.stderr)
        content = """
‫الجمهورية الجزائرية الديمقراطية الشعبية
رئاسة الجمهورية
الأمانة العامة للحكومة
القانون المدني
سنة 2007‬
‫الأمر رقم 75-8 المؤرخ في 20 رمضان عام 1395 الموافق 26 سبتمبر سنة 1975،
المتضمن القانون المدني، المعدل والمتمم
باسم الشعب
إن رئيس الحكومة، رئيس مجلس الوزراء،
- بناء على تقرير وزير العدل، حامل الأختام،
- وبعد استطلاع رأي مجلس الوزراء،
يأمر بما يلي :
الكتاب الأول
أحكام عامة
الباب الأول
آثار القوانين وتطبيقها
المادة الأولى : يسري القانون على جميع المسائل التي تتناولها نصوصه في لفظها أو في فحواها.
المادة 2 : لا يسري القانون إلا على ما يقع في المستقبل ولا يكون له أثر رجعي.
المادة 3 : تحسب الآجال بالتقويم الميلادي ما لم ينص القانون على خلاف ذلك.
المادة 4 : تطبق القوانين في تراب الجمهورية الجزائرية الديمقراطية الشعبية ابتداء من يوم نشرها في الجريدة الرسمية.
المادة 5 : يخضع كل سكان القطر الجزائري لقوانين الشرطة والأمن.
‫الفصل الأول
تنازع القوانين من حيث الزمان
المادة 6 : (معدلة) تسري القوانين المتعلقة بالأهلية على جميع الأشخاص الذين تتوفر فيهم الشروط المنصوص عليها.
المادة 7 : (معدلة) تطبق النصوص الجديدة المتعلقة بالاجراءات .حالا
المادة 8 : (معدلة) تخضع الأدلة المعدة مقدما للنصوص المعمول بها.
الفصل الثاني
تنازع القوانين من حيث المكان
المادة 9 : يكون القانون الجزائري هو المرجع في تكييف العلاقات...
الباب الثاني
الأشخاص الطبيعيون
المادة 10 : تبدأ شخصية الإنسان بتمام ولادته حيا...
المادة 11 : تنتهي شخصية الإنسان بموته.
الكتاب الثاني
الالتزامات والعقود
الباب الأول
مصادر الالتزام
المادة 12 : ...
"""
    else:
        filepath = sys.argv[1]
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()
        except FileNotFoundError:
            print(f"Error: File not found at '{filepath}'", file=sys.stderr)
            sys.exit(1)
        except Exception as e:
            print(f"Error reading file: {e}", file=sys.stderr)
            sys.exit(1)

    if not content:
        print("Error: No content to parse.", file=sys.stderr)
        sys.exit(1)

    # 1. Parse the document text into a data structure
    parsed_structure = parse_document(content)
    
    # 2. Format the data structure into the final string
    full_output = ""
    for book in parsed_structure:
        full_output += format_hierarchy(book)
        
    # 3. Print the result
    print(full_output.strip())

if __name__ == "__main__":
    main()

import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
try:
    from docx import Document
    doc = Document('第三部分.docx')
    for para in doc.paragraphs:
        if para.text.strip():
            print(para.text)
except ImportError:
    print("请安装python-docx: pip install python-docx", file=sys.stderr)
    sys.exit(1)
except Exception as e:
    print(f"错误: {e}", file=sys.stderr)
    sys.exit(1)


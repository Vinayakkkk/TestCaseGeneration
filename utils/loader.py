from langchain_core.documents import Document
import base64
import os
import requests
import json

def load_prd(file_path):
    """Load and extract text from image files using Ollama vision model"""
    
    # Check if file exists
    if not os.path.exists(file_path):
        return [Document(page_content=f"File not found: {file_path}")]
    
    # Get file extension
    file_ext = os.path.splitext(file_path)[1].lower()
    
    # If it's an image file, use vision model to extract content
    if file_ext in ['.png', '.jpg', '.jpeg', '.gif', '.webp']:
        return extract_from_image(file_path)
    
    # If it's a text file, read directly
    elif file_ext in ['.txt', '.md']:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        return [Document(page_content=content)]
    
    # Default fallback
    return [Document(page_content=f"Unsupported file type: {file_ext}")]


def extract_from_image(image_path):
    """Extract text from image using Ollama vision model (llava) via direct API"""
    try:
        # Read and encode image
        with open(image_path, 'rb') as img_file:
            image_data = base64.standard_b64encode(img_file.read()).decode('utf-8')
        
        # Simpler, faster prompt
        prompt = """Extract from this screenshot:
- Page name/title
- All input fields with labels
- All buttons and their purposes
- Any validation messages or rules
- Navigation flow"""
        
        # Call Ollama API directly with image and shorter timeout
        print(f"📸 Analyzing image: {image_path}...")
        response = requests.post(
            'http://localhost:11434/api/generate',
            json={
                'model': 'llava:7b',
                'prompt': prompt,
                'images': [image_data],
                'stream': False
            },
            timeout=120  # Increased to 120 seconds
        )
        
        if response.status_code == 200:
            result = response.json()
            text = result.get('response', '').strip()
            if text:
                print(f"✅ Image analyzed successfully")
                return [Document(page_content=text)]
        
        print(f"⚠️ Ollama returned status {response.status_code}, trying OCR fallback...")
        return extract_with_pytesseract(image_path)
    
    except requests.exceptions.Timeout:
        print("⏱️ Ollama request timed out. Make sure:")
        print("   1. Ollama is running: ollama serve")
        print("   2. Model is loaded: ollama run llava:7b")
        try:
            return extract_with_pytesseract(image_path)
        except:
            return [Document(page_content="Timeout: Ollama may be busy. Try restarting ollama serve.")]
    
    except requests.exceptions.ConnectionError:
        print("❌ Cannot connect to Ollama (http://localhost:11434)")
        print("   Start Ollama in another terminal: ollama serve")
        try:
            return extract_with_pytesseract(image_path)
        except:
            return [Document(page_content="Ollama not running. Please start with: ollama serve")]
    
    except Exception as e:
        print(f"Error reading image: {e}")
        try:
            return extract_with_pytesseract(image_path)
        except:
            return [Document(page_content=f"Failed to extract text from image: {image_path}")]


def extract_with_pytesseract(image_path):
    """Fallback: Extract text using pytesseract OCR"""
    try:
        from PIL import Image
        import pytesseract
        
        img = Image.open(image_path)
        text = pytesseract.image_to_string(img)
        return [Document(page_content=text if text.strip() else "No text detected in image")]
    except ImportError:
        return [Document(page_content="pytesseract not installed. Install with: pip install pytesseract pillow")]
    except Exception as e:
        return [Document(page_content=f"OCR extraction failed: {str(e)}")]


def load_pdf_document(pdf_path):
    """Load and extract text from PDF file"""
    try:
        if not os.path.exists(pdf_path):
            return [Document(page_content=f"PDF file not found: {pdf_path}")]
        
        from PyPDF2 import PdfReader
        
        print(f"📄 Loading PRD from PDF: {pdf_path}...")
        
        pdf_reader = PdfReader(pdf_path)
        all_text = ""
        
        # Extract text from all pages
        for page_num, page in enumerate(pdf_reader.pages, 1):
            text = page.extract_text()
            if text.strip():
                all_text += f"\n--- Page {page_num} ---\n{text}\n"
        
        if all_text.strip():
            print(f"✅ PRD loaded successfully ({len(pdf_reader.pages)} pages)")
            return [Document(page_content=f"PRODUCT REQUIREMENTS DOCUMENT (PRD)\n{'='*50}\n{all_text}")]
        else:
            return [Document(page_content="PDF loaded but no text content found")]
    
    except ImportError:
        return [Document(page_content="PyPDF2 not installed. Install with: pip install PyPDF2")]
    except Exception as e:
        return [Document(page_content=f"Error loading PDF: {str(e)}")]







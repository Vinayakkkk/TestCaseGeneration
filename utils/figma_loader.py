import requests
import json
from langchain_core.documents import Document
from LangChain_QA.config import FIGMA_API_KEY, FIGMA_FILE_ID, FIGMA_API_URL


def load_figma_design():
    """Fetch and analyze entire Figma design structure"""
    
    if not FIGMA_API_KEY or not FIGMA_FILE_ID:
        return [Document(page_content="Error: FIGMA_API_KEY and FIGMA_FILE_ID not configured in config.py")]
    
    try:
        print(f"📥 Fetching Figma design...")
        
        # Get file structure
        headers = {"X-Figma-Token": FIGMA_API_KEY}
        
        # Fetch the file
        file_url = f"{FIGMA_API_URL}/files/{FIGMA_FILE_ID}"
        response = requests.get(file_url, headers=headers, timeout=30)
        
        if response.status_code != 200:
            error = response.json() if response.status_code == 401 else str(response.text)
            return [Document(page_content=f"Figma API Error: {error}. Check API key and File ID.")]
        
        file_data = response.json()
        
        # Extract all screens/frames with their content
        screens_info = extract_screens(file_data)
        
        # Get high-fidelity export URLs for images
        screen_images = get_screen_exports(headers, file_data)
        
        # Combine all information
        design_doc = format_design_document(screens_info, screen_images)
        
        print(f"✅ Figma design loaded successfully ({len(screens_info)} screens found)")
        return [Document(page_content=design_doc)]
        
    except requests.exceptions.Timeout:
        return [Document(page_content="Error: Figma API request timed out")]
    except Exception as e:
        return [Document(page_content=f"Error loading Figma design: {str(e)}")]


def extract_screens(file_data):
    """Extract all screens/frames from Figma file"""
    screens = {}
    
    def traverse_nodes(node, path=""):
        """Recursively traverse Figma nodes"""
        node_name = node.get('name', 'Unnamed')
        node_type = node.get('type', '')
        
        # Check if this is a screen/frame
        if node_type in ['FRAME', 'BOARD', 'COMPONENT']:
            screen_path = f"{path}/{node_name}" if path else node_name
            screens[screen_path] = {
                'name': node_name,
                'type': node_type,
                'elements': extract_elements(node),
                'description': node.get('description', '')
            }
        
        # Traverse children
        if 'children' in node:
            for child in node['children']:
                traverse_nodes(child, f"{path}/{node_name}" if path else node_name)
    
    # Start traversal from document root
    if 'document' in file_data:
        for node in file_data['document'].get('children', []):
            traverse_nodes(node)
    
    return screens


def extract_elements(node):
    """Extract UI elements from a frame"""
    elements = []
    
    def process_element(elem, depth=0):
        """Process individual elements"""
        elem_type = elem.get('type', '')
        elem_name = elem.get('name', '')
        
        # Extract relevant information
        if elem_type in ['TEXT', 'INPUT', 'BUTTON', 'COMPONENT_INSTANCE', 'COMPONENT']:
            element_info = {
                'name': elem_name,
                'type': elem_type,
                'visible': elem.get('visible', True),
            }
            
            # Text content
            if 'characters' in elem:
                element_info['content'] = elem.get('characters', '')
            
            # Component info
            if elem_type == 'COMPONENT_INSTANCE':
                element_info['component'] = elem.get('componentId', '')
            
            elements.append(element_info)
        
        # Process children
        if 'children' in elem:
            for child in elem['children']:
                process_element(child, depth + 1)
    
    if 'children' in node:
        for child in node['children']:
            process_element(child)
    
    return elements


def get_screen_exports(headers, file_data):
    """Get export URLs for all screens"""
    exports = {}
    
    # Collect all frame IDs
    frame_ids = []
    
    def collect_frames(node):
        if node.get('type') in ['FRAME', 'BOARD']:
            frame_ids.append(node['id'])
        if 'children' in node:
            for child in node['children']:
                collect_frames(child)
    
    if 'document' in file_data:
        for node in file_data['document'].get('children', []):
            collect_frames(node)
    
    # Get export URLs (if available)
    if frame_ids:
        try:
            export_url = f"{FIGMA_API_URL}/files/{FIGMA_FILE_ID}/export"
            export_response = requests.get(
                export_url,
                headers=headers,
                params={'ids': ','.join(frame_ids[:5]), 'format': 'png', 'scale': 2},
                timeout=30
            )
            if export_response.status_code == 200:
                exports = export_response.json().get('images', {})
        except:
            pass
    
    return exports


def format_design_document(screens_info, screen_images):
    """Format all screens information into a document"""
    doc = "FIGMA DESIGN SPECIFICATION\n"
    doc += "=" * 50 + "\n\n"
    
    # List all screens/flow
    doc += "SCREENS & FLOW:\n"
    doc += "-" * 30 + "\n"
    for i, (screen_path, screen_data) in enumerate(screens_info.items(), 1):
        doc += f"\n{i}. {screen_path}\n"
        if screen_data.get('description'):
            doc += f"   Description: {screen_data['description']}\n"
        
        # List elements
        elements = screen_data.get('elements', [])
        if elements:
            doc += "   Elements:\n"
            for elem in elements:
                elem_type = elem.get('type', '')
                elem_name = elem.get('name', '')
                content = elem.get('content', '')
                doc += f"     - [{elem_type}] {elem_name}"
                if content:
                    doc += f" ('{content}')"
                doc += "\n"
    
    doc += "\n" + "=" * 50 + "\n"
    doc += "DETAILED ANALYSIS:\n"
    doc += "-" * 30 + "\n\n"
    
    # Detailed screen information
    for screen_path, screen_data in screens_info.items():
        doc += f"\nSCREEN: {screen_path}\n"
        doc += "=" * 40 + "\n"
        
        elements = screen_data.get('elements', [])
        
        # Group elements by type
        input_fields = [e for e in elements if 'INPUT' in e.get('type', '') or 'input' in e.get('name', '').lower()]
        buttons = [e for e in elements if 'BUTTON' in e.get('type', '') or 'button' in e.get('name', '').lower()]
        text_elements = [e for e in elements if e.get('type') == 'TEXT']
        
        if input_fields:
            doc += "\nINPUT FIELDS:\n"
            for field in input_fields:
                doc += f"  - {field.get('name')}: {field.get('content', '')}\n"
        
        if buttons:
            doc += "\nBUTTONS:\n"
            for btn in buttons:
                doc += f"  - {btn.get('name')}: {btn.get('content', '')}\n"
        
        if text_elements:
            doc += "\nTEXT/LABELS:\n"
            for txt in text_elements[:5]:  # Limit to first 5
                if txt.get('content'):
                    doc += f"  - {txt.get('content')}\n"
    
    return doc


def load_figma_or_image(file_path):
    """Load from Figma API only (no fallback to image)"""
    
    # Load only from Figma API
    return load_figma_design()

import json
import re

def parse_json(response):
    try:
        # Remove markdown code blocks
        response = re.sub(r'```(?:json)?\s*', '', response)
        
        # Try to find and parse JSON object or array
        # Look for JSON object first
        match = re.search(r'\{.*\}', response, re.DOTALL)
        if match:
            try:
                return json.loads(match.group())
            except:
                pass
        
        # Try to find JSON array
        match = re.search(r'\[.*\]', response, re.DOTALL)
        if match:
            try:
                return json.loads(match.group())
            except:
                pass
        
        # If no match found, try to parse the entire response
        return json.loads(response)
    except Exception as e:
        print(f"Debug: Parser error - {e}")
        return None

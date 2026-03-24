from LangChain_QA.utils.figma_loader import load_figma_or_image
from LangChain_QA.utils.loader import load_pdf_document
from LangChain_QA.utils.splitter import split_docs
from LangChain_QA.utils.retriever import create_vectorstore, get_retriever
from LangChain_QA.utils.router import is_prd_related
from LangChain_QA.utils.parser import parse_json

from LangChain_QA.llm.ollama_client import get_llm, get_embeddings
from LangChain_QA.config import TOP_K, FIGMA_API_KEY, FIGMA_FILE_ID

import json
import os

# Load & prepare data from BOTH Figma design and PRD document
print("\n📚 Loading design from Figma...")
figma_docs = load_figma_or_image("LangChain_QA/PRD/New.png")

print("📄 Loading PRD document...")
prd_docs = load_pdf_document("LangChain_QA/PRD/Product Requirements Document (PRD).pdf")

# Combine Figma design and PRD documents
all_documents = figma_docs + prd_docs

# Split all documents
docs = split_docs(all_documents)

embeddings = get_embeddings()
db = create_vectorstore(docs, embeddings)
retriever = get_retriever(db, TOP_K)

llm = get_llm()

# Store complete Figma content to ensure ALL screens are included
complete_figma_content = "\n".join([doc.page_content for doc in figma_docs])

# User input
query = input("\n💬 Enter your query (e.g., 'generate testcases' or 'generate end to end testcases'): ")

# Default context
context = ""
figma_context = ""
prd_context = ""

# Routing
if is_prd_related(query):
    retrieved_docs = retriever.invoke(query)
    
    # Always include COMPLETE Figma design with ALL screens (not filtered by query)
    # This ensures test cases are generated for ALL screens
    figma_context = complete_figma_content
    
    # Extract PRD context from retrieved documents
    # PRD should have "PRD" in header or be from the PRD document
    prd_context = ""
    print("\n📖 Processing Documents:")
    print(f"  ✅ Using COMPLETE Figma Design ({len(figma_docs)} screen(s))")
    
    for doc in retrieved_docs:
        # Check if this doc is from PRD content
        if ("PRODUCT REQUIREMENTS" in doc.page_content[:300].upper() or 
            "PRD" in doc.page_content[:200].upper() or
            "REQUIREMENT" in doc.page_content[:200].upper()):
            prd_context += doc.page_content + "\n\n"
    
    # If PRD context wasn't found in retrieved docs, extract from prd_docs
    if not prd_context and prd_docs:
        prd_context = "\n".join([doc.page_content for doc in prd_docs])
    
    if prd_context:
        print(f"  ✅ Using PRD Document")
    
    context = f"""
=== FIGMA DESIGN (ALL SCREENS) ===
{figma_context}

=== PRD (REQUIREMENTS) ===
{prd_context}
"""
    
    print(f"\n🎯 Context prepared: Figma + PRD combined for comprehensive test generation")



    # Check if user wants end-to-end flow
    is_e2e = any(word in query.lower() for word in ['end', 'flow', 'journey', 'e2e', 'complete'])
    
    if is_e2e:
        # End-to-end flow test cases
        final_prompt = f"""
You are a QA Automation Engineer specializing in End-to-End (E2E) testing.

⚠️  CRITICAL INSTRUCTION: You MUST analyze ALL SCREENS in the Figma design provided!

Your task:
1. Review ALL SCREENS in the FIGMA DESIGN section below
2. Understand the complete user journey across ALL screens
3. Reference PRD requirements for business rules
4. Generate test cases for the ENTIRE flow across all screens

Generate test cases that cover:
1. **User Journey/Flow Tests**: Complete happy path across ALL screens (from FIGMA flow + PRD rules)
2. **Inter-Screen Transitions**: Navigation between screens (from FIGMA) + business flow (from PRD)
3. **Screen-by-Screen Tests**: Specific test cases for EACH screen you find
4. **Data Persistence**: Data retained across screens per requirements
5. **Validation & Error Handling**: Field validations and error handling per PRD
6. **Business Rules**: Rules spanning multiple screens (from PRD)
7. **Edge Cases**: Boundary conditions per requirements (from PRD)
8. **Negative Flows**: Alternative paths (from PRD)

Output ONLY ONE JSON object with test cases for ALL screens:

{{
  "test_cases": [
    {{
      "test_case_id": "",
      "title": "",
      "type": "flow|validation|error|navigation",
      "screens_involved": [],
      "steps": [],
      "expected_result": "",
      "priority": "Critical|High|Medium|Low"
    }}
  ]
}}

FIGMA DESIGN (ALL SCREENS):
{context}

Query: {query}
"""
    else:
        # Screen-specific test cases (but for ALL screens)
        final_prompt = f"""
You are a QA Automation Engineer.

⚠️  CRITICAL INSTRUCTION: Generate test cases for EVERY SCREEN in the Figma design below!

Your job is to create test cases that validate:
1. **Each Screen Individually**: Test every screen you find in FIGMA design
2. **UI Correctness**: Buttons, fields, labels, layout for each screen
3. **Requirement Compliance**: Business rules and validations from PRD for each screen
4. **Navigation**: How screens connect to each other

Rules:
- Output ONLY ONE JSON object with test cases for ALL screens
- No multiple JSON blocks
- Do NOT skip any screen in the Figma design
- Each screen gets its own test cases
- No extra text outside JSON

Format:
{{
  "test_cases": [
    {{
      "test_case_id": "",
      "title": "",
      "screen": "",
      "steps": [],
      "expected_result": "",
      "priority": "High|Medium|Low"
    }}
  ]
}}

Test Case Categories (for EACH screen):
- **UI Validation**: Verify UI elements for this screen exist and are correct
- **Functional Tests**: Verify behavior matches PRD requirements
- **Validation Tests**: Verify all field validations work on this screen
- **Error Handling**: Verify error scenarios and messages
- **Navigation**: Test transitions to other screens
- **Edge Cases**: Test boundary conditions and invalid inputs

FIGMA DESIGN (ALL SCREENS):
{context}

Query: {query}
"""
else:
    final_prompt = query

# LLM call
print("\n🤖 Generating test cases...")
response = llm.invoke(final_prompt)

# Handle response content properly
if hasattr(response, "content"):
    response_text = response.content
else:
    response_text = str(response)

# Parse JSON
parsed = parse_json(response_text)

# Ensure output folder exists
os.makedirs("output", exist_ok=True)

# Save and display results
if parsed:
    output_file = "output/testcases.json"
    with open(output_file, "w") as f:
        json.dump(parsed, f, indent=2)
    print(f"\n✅ Test cases generated successfully!")
    print(f"📁 Saved to: {output_file}\n")
    print("📋 Test Cases:")
    print(json.dumps(parsed, indent=2))
else:
    print("\n❌ Failed to parse test cases from LLM response")
    print("Raw response:")
    print(response_text)


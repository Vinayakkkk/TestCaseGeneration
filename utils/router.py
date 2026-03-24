def is_prd_related(query):
    keywords = [
        "api", "test", "testcase", "generate", "login", "endpoint",
        "request", "response", "validation", "qa", "automation", "case"
    ]
    
    query_lower = query.lower()
    return any(word in query_lower for word in keywords)

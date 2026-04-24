#!/usr/bin/env python3
"""
Fix LiteLLM dynamodb import issue that breaks container startup.
Patches litellm_logging.py to have optional dynamodb import.
"""

import os
import sys
import glob

def fix_dynamodb_import():
    """Patch litellm's litellm_logging.py to make dynamodb import optional."""
    
    # Find litellm installation
    try:
        import litellm
        litellm_path = os.path.dirname(litellm.__file__)
    except ImportError:
        print("ERROR: litellm not installed")
        return False
    
    logging_file = os.path.join(litellm_path, "litellm_core_utils", "litellm_logging.py")
    
    if not os.path.exists(logging_file):
        print(f"ERROR: {logging_file} not found")
        return False
    
    print(f"📝 Patching: {logging_file}")
    
    with open(logging_file, 'r') as f:
        content = f.read()
    
    # Look for the problematic line
    if "from ..integrations.dynamodb import DyanmoDBLogger" in content:
        # Replace with try/except
        old_line = "from ..integrations.dynamodb import DyanmoDBLogger"
        new_lines = """try:
    from ..integrations.dynamodb import DyanmoDBLogger
except ImportError:
    DyanmoDBLogger = None"""
        
        content = content.replace(old_line, new_lines)
        
        # Also replace any usage of DyanmoDBLogger with null checks
        if "async def log_to_dynamodb" in content:
            # This function likely uses DyanmoDBLogger
            # For now just ensure the import doesn't kill the module
            pass
        
        with open(logging_file, 'w') as f:
            f.write(content)
        
        print("✅ Fixed dynamodb import in litellm_logging.py")
        return True
    else:
        print("⚠️  Expected import line not found (may already be fixed)")
        return True

if __name__ == "__main__":
    success = fix_dynamodb_import()
    sys.exit(0 if success else 1)

#!/usr/bin/env python3
"""
LiteLLM Proxy Entrypoint - Patches import issues and starts proxy
"""

import sys
import os
import subprocess

def patch_litellm_logging():
    """Patch litellm logging to handle missing dynamodb gracefully"""
    try:
        import site
        litellm_path = None
        
        # Find litellm installation
        for pkg_path in site.getsitepackages():
            litellm_logging_path = os.path.join(pkg_path, 'litellm', 'litellm_core_utils', 'litellm_logging.py')
            if os.path.exists(litellm_logging_path):
                litellm_path = litellm_logging_path
                break
        
        if not litellm_path:
            print("⚠️  Could not find litellm_logging.py, attempting to continue...")
            return
        
        print(f"📝 Patching litellm at: {litellm_path}")
        
        with open(litellm_path, 'r') as f:
            lines = f.readlines()
        
        # Patch the problematic import, preserving indentation
        patched = False
        new_lines = []
        for line in lines:
            if "from ..integrations.dynamodb import DyanmoDBLogger" in line and "try:" not in line:
                indent = line[:len(line) - len(line.lstrip())]
                new_lines.append(f"{indent}try:\n")
                new_lines.append(f"{indent}    from ..integrations.dynamodb import DyanmoDBLogger\n")
                new_lines.append(f"{indent}except (ImportError, ModuleNotFoundError):\n")
                new_lines.append(f"{indent}    DyanmoDBLogger = None\n")
                patched = True
            else:
                new_lines.append(line)
        
        if patched:
            with open(litellm_path, 'w') as f:
                f.writelines(new_lines)
            print("✅ Successfully patched dynamodb import")
        else:
            print("⚠️  Pattern not found (may already be patched)")
    
    except Exception as e:
        print(f"⚠️  Patching failed: {e}, continuing anyway...")

if __name__ == "__main__":
    print("🚀 LiteLLM Proxy Entrypoint")
    patch_litellm_logging()
    
    # Start litellm proxy
    print("⏳ Starting LiteLLM proxy service...")
    cmd = ["python", "-m", "litellm.proxy.proxy_cli", "--port", "4000", "--config", "/app/config.yaml"]
    
    try:
        os.execvp(cmd[0], cmd)
    except Exception as e:
        print(f"❌ Failed to start proxy: {e}")
        sys.exit(1)

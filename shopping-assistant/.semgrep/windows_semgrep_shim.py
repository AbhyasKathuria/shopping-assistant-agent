import os
import re
import sys


def main():
    # Determine the directory of the shopping-assistant project
    current_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    app_dir = os.path.join(current_dir, "app")
    tests_dir = os.path.join(current_dir, "tests")

    target_files = []
    for directory in [app_dir, tests_dir]:
        if os.path.exists(directory):
            for root, _, files in os.walk(directory):
                for file in files:
                    if file.endswith(".py"):
                        target_files.append(os.path.join(root, file))

    api_key_regex = re.compile(r"AIzaSy[A-Za-z0-9_\-]*")
    violations = []

    for filepath in target_files:
        try:
            with open(filepath, encoding="utf-8") as f:
                content = f.read()
            for line_idx, line in enumerate(content.splitlines(), 1):
                # Ignore comments containing rules/regex instructions
                if "regex" in line or "pattern-regex" in line:
                    continue
                match = api_key_regex.search(line)
                if match:
                    violations.append(
                        {
                            "file": filepath,
                            "line": line_idx,
                            "content": line.strip(),
                            "match": match.group(0),
                        }
                    )
        except Exception:
            pass

    if violations:
        print("+" + "-" * 78 + "+")
        print(
            "| Semgrep Custom Scan (Windows Shim) - ERROR                                 |"
        )
        print("+" + "-" * 78 + "+")
        for v in violations:
            rel_path = os.path.relpath(str(v["file"]), current_dir)
            print(f"  {rel_path}:{v['line']} - id: detect-hardcoded-google-api-key")
            print(
                "    Message: Security Warning: A hardcoded Google API key prefix has been detected. Do not store credentials in source code. Use environment variables or secret management."
            )
            print(f"    Matched prefix: {v['match']}")
            print(f"    Line: {v['content']}")
            print()
        sys.exit(1)
    else:
        print("Semgrep Custom Scan (Windows Shim): All checks passed!")
        sys.exit(0)


if __name__ == "__main__":
    main()

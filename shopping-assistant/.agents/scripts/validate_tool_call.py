import json
import re
import sys


def main():
    try:
        # Read hook input from stdin
        input_data = json.load(sys.stdin)
    except Exception as e:
        # If parsing fails, deny the execution for safety
        print(
            json.dumps(
                {
                    "decision": "deny",
                    "reason": f"Security Gate: Failed to parse hook input JSON: {e!s}",
                }
            )
        )
        sys.exit(0)

    tool_call = input_data.get("toolCall", {})
    args = tool_call.get("args", {})
    command_line = args.get("CommandLine", "")

    # Patterns to match destructive shell commands
    destructive_patterns = [
        # Match rm -rf /, rm -r -f /, etc. (both Unix and Windows slashes/drives)
        r"rm\s+-(?:[rf]{2,}|r\s+-f|f\s+-r)\s+/",
        r"rm\s+-(?:[rf]{2,}|r\s+-f|f\s+-r)\s+C:\\",
        # Match Windows equivalents like rmdir /s /q targeting system roots
        r"rmdir\s+/s\s+/q\s+/",
        r"rmdir\s+/s\s+/q\s+C:\\",
    ]

    is_destructive = False
    for pattern in destructive_patterns:
        if re.search(pattern, command_line, re.IGNORECASE):
            is_destructive = True
            break

    if is_destructive:
        output = {
            "decision": "deny",
            "reason": f"Security Gate: Execution blocked. The command '{command_line}' was flagged as destructive.",
        }
    else:
        output = {
            "decision": "allow",
            "reason": "Security Gate: Command passed validation.",
        }

    # Print the JSON decision to stdout
    print(json.dumps(output))


if __name__ == "__main__":
    main()

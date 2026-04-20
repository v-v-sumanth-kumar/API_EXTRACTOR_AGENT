import json
import time
import re
from openai import OpenAI, RateLimitError, BadRequestError
from tools.tool_definitions import TOOLS, execute_tool

MAX_RETRIES = 5
BASE_DELAY = 5
MODEL = "grok-4-1-fast-non-reasoning"
BASE_URL = "https://api.x.ai/v1"


def _call_with_retry(client: OpenAI, messages: list, system_prompt: str):
    full_messages = [{"role": "system", "content": system_prompt}] + messages
    for attempt in range(MAX_RETRIES):
        try:
            return client.chat.completions.create(
                model=MODEL,
                messages=full_messages,
                tools=TOOLS,
                tool_choice="auto",
                temperature=0,
            )
        except RateLimitError as e:
            delay = min(BASE_DELAY * (2 ** attempt), 60)
            m = re.search(r'try again in (\d+\.?\d*)s', str(e), re.IGNORECASE)
            if m:
                delay = max(delay, float(m.group(1)) + 1)
            print(f"   💤 Rate limited. Waiting {delay:.0f}s (attempt {attempt + 1}/{MAX_RETRIES})...")
            time.sleep(delay)
        except BadRequestError as e:
            # Try to recover malformed tool calls
            err = str(e)
            if "tool" in err.lower() and _recover_failed_tool_call(err, messages, None, ""):
                continue
            raise
    raise RuntimeError(f"Failed after {MAX_RETRIES} retries")


def _recover_failed_tool_call(err: str, messages: list, repo_path, agent_name: str) -> bool:
    m = re.search(r'<function=(\w+)\s*(\{.*?\})\s*>', err, re.DOTALL)
    if not m or not repo_path:
        return False
    name = m.group(1)
    try:
        args = json.loads(m.group(2))
    except json.JSONDecodeError:
        return False
    print(f"   🔄 Recovering failed tool call: {name}({args})")
    result = execute_tool(name, args, repo_path)
    if len(result) > 20000:
        result = result[:20000] + "\n...[TRUNCATED]..."
    messages.append({"role": "assistant", "content": f"I need to call {name}."})
    messages.append({"role": "user", "content": f"Result of {name}({json.dumps(args)}):\n\n{result}"})
    return True


def run_agent_loop(
    client: OpenAI,
    system_prompt: str,
    user_message: str,
    repo_path: str,
    agent_name: str = "Agent",
    max_turns: int = 40,
) -> str:
    """
    ReAct agent loop using xAI Grok tool-calling.
    Runs until the LLM calls `done` or max_turns is reached.
    """
    print(f"\n{'='*60}")
    print(f"🤖 {agent_name} starting...")
    print(f"{'='*60}")

    messages = [{"role": "user", "content": user_message}]

    for turn in range(max_turns):
        response = _call_with_retry(client, messages, system_prompt)
        msg = response.choices[0].message

        # No tool calls
        if not msg.tool_calls:
            content = msg.content or ""
            if content:
                print(f"   💭 {agent_name} thinking: {content[:120]}...")
            messages.append({"role": "assistant", "content": content})
            messages.append({
                "role": "user",
                "content": "Continue. Use your tools to proceed, or call `done` with your result.",
            })
            continue

        # Append assistant message with tool calls
        messages.append({
            "role": "assistant",
            "content": msg.content or "",
            "tool_calls": [
                {
                    "id": tc.id,
                    "type": "function",
                    "function": {"name": tc.function.name, "arguments": tc.function.arguments},
                }
                for tc in msg.tool_calls
            ],
        })

        # Execute each tool call
        done_result = None
        for tc in msg.tool_calls:
            name = tc.function.name
            try:
                args = json.loads(tc.function.arguments)
            except json.JSONDecodeError:
                args = {}

            print(f"   🔧 {agent_name} → {name}({', '.join(f'{k}={repr(v)[:60]}' for k, v in args.items())})")
            result = execute_tool(name, args, repo_path)

            if name == "done":
                done_result = result
                messages.append({"role": "tool", "tool_call_id": tc.id, "content": "saved"})
            else:
                if len(result) > 20000:
                    result = result[:20000] + "\n...[TRUNCATED]..."
                messages.append({"role": "tool", "tool_call_id": tc.id, "content": result})

        if done_result is not None:
            print(f"   ✅ {agent_name} finished (turn {turn + 1})")
            return done_result

    print(f"   ⚠️  {agent_name} hit max turns ({max_turns})")
    return "{}"

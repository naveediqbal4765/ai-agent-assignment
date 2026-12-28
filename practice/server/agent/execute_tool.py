from collections.abc import Callable

from lmnr import observe
from pydantic import ValidationError

from agent.callbacks import deny
from agent.tools import TOOLS
from agent.tools.tool import Tool

DENIED = (
    "Approval was not granted. The tool did not run. "
    "Tell the user what happened and wait for new instructions."
)


# The model asked for a tool. We look it up, check its arguments and run it.
# Whatever happens, the model gets text back, so it can tell the user.
@observe(span_type="TOOL")
def execute_tool(
    name: str,
    args: dict,
    tools: dict[str, Tool] = TOOLS,
    approve: Callable[[str, dict], bool] = deny,
) -> str:
    tool = tools.get(name)
    if tool is None:
        return f"Unknown tool: {name}"

    try:
        checked_args = tool.args.model_validate(args)
    except ValidationError as error:
        return f"Invalid arguments for {name}: {error}"

    if tool.needs_approval and not approve(name, checked_args.model_dump(mode="json")):
        return DENIED

    # A tool that fails must not crash the agent. We tell the model what went
    # wrong instead, so it can try something else or explain it to the user.
    try:
        return str(tool.execute(checked_args))
    except Exception as error:
        return f"Error running {name}: {error}"

from agent.tools.date_time import date_time_tool
from agent.tools.roll_dice import dice_tool
from agent.tools.tool import Tool
from agent.tools.weather import weather_tool

# All the tools the agent can use, by name.
TOOLS: dict[str, Tool] = {
    tool.name: tool for tool in [date_time_tool, weather_tool, dice_tool]
}
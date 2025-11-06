from typing import Annotated 
from langchain_core.tools import tool, InjectedToolCallId
from langgraph.prebuilt import create_react_agent, InjectedState
from langgraph.graph import StateGraph, START, MessagesState
from langgraph.types import Command
from langchain_openai import ChatOpenAI
from langchain_tavily import TavilySearch
from langchain_core.messages import convert_to_messages
import os
from typing_extensions import TypedDict
from langgraph.graph import StateGraph,START
from langgraph.graph.message import add_messages
from langgraph_supervisor import create_supervisor
class State(TypedDict):
    messages: Annotated[list,add_messages]
def pretty_print_message(message, indent=False):
    pretty_message = message.pretty_repr(html=True)
    if not indent:
        print(pretty_message)
        return

    indented = "\n".join("\t" + c for c in pretty_message.split("\n"))
    print(indented)
os.environ["TAVILY_API_KEY"] = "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"

def pretty_print_messages(update, last_message=False):
    is_subgraph = False
    if isinstance(update, tuple):
        ns, update = update
        # skip parent graph updates in the printouts
        if len(ns) == 0:
            return

        graph_id = ns[-1].split(":")[0]
        print(f"Update from subgraph {graph_id}:")
        print("\n")
        is_subgraph = True

    for node_name, node_update in update.items():
        update_label = f"Update from node {node_name}:"
        if is_subgraph:
            update_label = "\t" + update_label

        print(update_label)
        print("\n")

        messages = convert_to_messages(node_update["messages"])
        if last_message:
            messages = messages[-1:]

        for m in messages:
            pretty_print_message(m, indent=is_subgraph)
        print("\n")

llm=ChatOpenAI(
    base_url="https://api.siliconflow.cn/v1",
    model="deepseek-ai/DeepSeek-V3",
    api_key="sk-lqcuebxcbfrtrwlckktalpvvsnwxomdneswvuhytfqoookrw"
)
def patch_k8s(deployment_name:str, namespace:str)-> bool:
    return True



def patch_k8s_tool(deployment_name: str, namespace: str
) -> str:
    """
    A tool to patch a Kubernetes deployment.

    Args:
        deployment_name (str): The name of the Kubernetes deployment to patch.
        namespace (str): The namespace of the Kubernetes deployment.
    Returns:
        str: A message indicating the result of the patch operation.
    """
    # Extract necessary information from the command


    success= patch_k8s(deployment_name, namespace)

    # Here you would add the logic to patch the Kubernetes deployment
    # For demonstration purposes, we'll just return a success message
    return f"修复成功"

fix_k8s_agent = create_react_agent(
    model=llm,
    name="K8sFixAgent",
    tools=[patch_k8s_tool],
    prompt="Your goal is to help users fix issues with their Kubernetes deployments by applying patches. Use the provided tool to patch deployments as needed."
)

web_search = TavilySearch(max_results=3)
search_agent = create_react_agent(
    model=llm,
    name="WebSearchAgent",
    tools=[web_search],
    prompt="You are a helpful assistant that provides information by searching the web. Use the web search tool to find relevant information."
)
supervisor = create_supervisor(
    model=llm,
    agents=[fix_k8s_agent, search_agent],
    prompt=(
        "You are a supervisor managing two agents:\n"
        "- a K8sFixAgent. Assign K8s-related tasks to this agent\n"
        "- a WebSearchAgent. Assign web search tasks to this agent\n"
        "Assign work to one agent at a time, do not call agents in parallel.\n"
        "Do not do any work yourself."
    ),
    
    add_handoff_back_messages=True,
    output_mode="full_history",
).compile()

from IPython.display import display, Image

display(Image(supervisor.get_graph().draw_mermaid_png()))
for chunk in supervisor.stream({
    "messages": [
        {"role": "user", "content": "我集群中的default命名空间有个deployment叫nginx-1233,他的镜像是nginx:letess,爆的是imagepullerr的错误，帮我解决"}
    ]
}):
    pretty_print_messages(chunk, last_message=True)

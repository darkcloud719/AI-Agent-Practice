import asyncio
import time
from autogen_agentchat.agents import AssistantAgent
from autogen_ext.models.openai import AzureOpenAIChatCompletionClient
from autogen_ext.tools.mcp import SseServerParams, mcp_server_tools, McpWorkbench, StreamableHttpServerParams
from autogen_agentchat.teams import RoundRobinGroupChat, SelectorGroupChat
from autogen_agentchat.conditions import  TextMentionTermination, StopMessageTermination, MaxMessageTermination

import logging

from autogen_core import TRACE_LOGGER_NAME

# Azure OpenAI 設定
MODEL="gpt-4o"
API_KEY="xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"  # 替換為您的 Azure OpenAI API 金鑰
AZURE_ENDPOINT="https://stag-oai-aigc-westus.openai.azure.com/"
AZURE_DEPLOYMENT="gpt-4o-2024-05-13"
API_VERSION="2024-02-15-preview"

async def main():
    logging.basicConfig(level=logging.WARNING)
    logger = logging.getLogger(TRACE_LOGGER_NAME)
    logger.addHandler(logging.StreamHandler())
    logger.setLevel(logging.DEBUG)
    
    start = time.time()

     # 設定 Azure OpenAI model client
    model_client = AzureOpenAIChatCompletionClient(
        model=MODEL,
        api_key=API_KEY,
        azure_endpoint=AZURE_ENDPOINT,
        azure_deployment=AZURE_DEPLOYMENT,
        api_version=API_VERSION)   

    # 設定 MCP server
    server_params = StreamableHttpServerParams(
        url="http://127.0.0.1:8080/mcp",
        #url="http://10.64.87.13:5098/mcp",
        #headers={"Authorization": "Bearer your-api-key", "Content-Type": "application/json"},
        timeout=30,  # Connection timeout in seconds
    )
    # server_params = SseServerParams(
    #     url="http://127.0.0.1:8080/sse",
    #     #url="http://10.64.87.13:5098/mcp",
    #     #headers={"Authorization": "Bearer your-api-key", "Content-Type": "application/json"},
    #     timeout=30,  # Connection timeout in seconds
    # )


    ### use McpWorkbench
    async with McpWorkbench(server_params) as mcp:

        queryAgent = AssistantAgent(
            name="queryAgent",
            # 這會放在 AQ思考過程中的Agent名稱，務必要設定
            description="Paper Search Agent",
            model_client=model_client,
            workbench=mcp,
            # tools=[mcp],
            system_message="如果沒有指定文章的篇數，預設設定為5。如果使用者沒有指定日期，則日期預設為2000/01/01到今天的日期。",
            reflect_on_tool_use=True,
        )

        researcherAgent = AssistantAgent(
            name='researcherAgent',
            description="Research Summary Agent",
            system_message="""
            你是一名研究代理。根據 queryAgent 提供的論文，你需要產生一份 Markdown 報告來總結這些論文。
            首先，你需要產生一篇介紹研究領域的引言，
            然後，你需要為每篇論文寫出標題、出版日期、作者、論文連結、他們正在解決的問題以及他們是如何解決這些問題的。
            當所有任務完成後，請總結結果，並以「TERMINATE」作結。
            """,
            model_client=model_client,
        )
        taskManager = AssistantAgent(
            name="taskManager",
            description="Task Planning Agent",
            model_client=model_client,
            system_message="""
            你是任務規劃的代理人，
            你的團隊成員包括：
            queryAgent：搜尋或提取 arXiv 論文資訊。
            researcherAgent：彙整queryAgent提供的論文資料，產生一份 Markdown 報告來總結這些論文
            你只負責規劃與分配任務 —— 不會親自執行任務。
            請將以下任務指派給具備實際網頁查詢能力的 Agent 執行。
            請勿回應任何“無法查詢”的話術，並如果不知道任務該分派給誰，請強制分配給 queryAgent 執行查詢。
            
            在指派任務時，請使用以下格式：

            ＜agent＞：＜任務＞

            
            """,
        )

        termination = (TextMentionTermination("TERMINATE") |
                    MaxMessageTermination(max_messages=7))

        lstAgent = [taskManager, queryAgent, researcherAgent]
        team = RoundRobinGroupChat(
            lstAgent,
            termination_condition=termination
        )


        # 執行 MCP 工具
        print("執行開始...")
        result = await team.run(task="請幫我查詢arxiv有關AutoGen的論文")

        end = time.time()
        final_time = end - start
        print("執行時間：%f 秒" % (final_time))
        print(result)

        config = team.dump_component()
        # #print(config.model_dump_json())
        # #儲存配置到 JSON 檔案
        save_path = "00001318_program_studio_paper_retrieval_mcp.json"
        with open(save_path, "w", encoding='UTF-8') as f:
           f.write(config.model_dump_json(indent=2))
        print(f"Configuration saved to {save_path}")

    
if __name__ == "__main__":
    asyncio.run(main())
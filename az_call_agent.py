from azure.identity import DefaultAzureCredential
from azure.core.credentials import AzureKeyCredential
from azure.ai.projects import AIProjectClient
import os
from dotenv import load_dotenv
import base64




load_dotenv()


endpoint = os.getenv("AZ_FOUNDRY_EP")
key = os.getenv("AZ_FOUNDRY_KEY")


project_client = AIProjectClient(
    endpoint=endpoint,
    credential=AzureKeyCredential(key)
)


my_agent = "MoneyMaker"
my_version = "2"


openai_client = project_client.get_openai_client(api_key=key)

# Reference the agent to get a response
response = openai_client.responses.create(
    input=[{"role": "user", "content":  [
                {"type": "input_text", "text": "Voglio investire in FIAT, NVIDIA e AliExpress"},
                #{"type": "input_file", "filename": "ordine_cliente_A.pdf", "file_data": f"data:application/pdf;base64,{dati}"}
                ]}
            ],
    extra_body={"agent_reference": {"name": my_agent, "version": my_version, "type": "agent_reference"}},
    # output_format={"type": "json_object"}  # Forza il modello a rispondere solo in JSON
    # response_format={ "type": "json_object" } # Forza il modello a rispondere solo in JSON
    
)


'''
    for item in response.output:
        print(f"Response text: {item    }")
'''
print(f"{response.output[-1].content[0].text}")
    
# print(f"Response output: {response.output}")
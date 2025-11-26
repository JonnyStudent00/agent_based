import mango
import asyncio


class DemandAgent(mango.Agent):
    def __init__(self, demand): 
        super().__init__()
        self.energy_demand =  # demand capacity (MW)





    def handle_message(self, content, meta):
        print(f"PlantAgent {self.aid} received message: {content}")
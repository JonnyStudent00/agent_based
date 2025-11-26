import mango
import asyncio

from RoundManager import RoundManager
from PlantAgent import PlantAgent
from BatteryAgent import BatteryAgent
from Serializer import Message
import random

DEMAND = [16.0, 10.0, 18.0, 19.0, 10.0, 4.0, 16.0, 21.0]


async def main():
    codec = mango.JSON()
    codec.add_serializer(*Message.__serializer__())

    round_manager = RoundManager()
    container = mango.create_tcp_container("127.0.0.1:9995", codec=codec)
    # Create agents
    plant1 = container.register(PlantAgent(10, 60, round_manager, demand=DEMAND))
    plant2 = container.register(PlantAgent(6, 58, round_manager, demand=DEMAND))
    battery = container.register(BatteryAgent(round_manager = round_manager, demand=DEMAND))

    plant1.neighbors = [plant2.addr, battery.addr]
    plant2.neighbors = [plant1.addr, battery.addr]
    battery.neighbors = [plant1.addr, plant2.addr]

    agents = [plant1, plant2, battery]

    admin_agent = random.choice(agents)
    admin_agent.admin = True
    async with mango.activate(container):
        # Simulation loop for every time steps
        round_manager.agent_count = len(agents)
        round_manager.round_event.set()  # start the first round
        for _ in range(len(DEMAND)):
            # wait until all agents have finished this round
            await round_manager.wait_round_end()
            # start next round
            round_manager.round_event.set()


#### main entry point
if __name__ == "__main__":
    asyncio.run(main())

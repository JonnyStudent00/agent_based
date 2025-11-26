import mango
import asyncio
from Serializer import Message
import random
from RoundManager import RoundManager


class PlantAgent(mango.Agent):
    def __init__(self, power, cost, round_manager: RoundManager, demand: list[float], time_steps=8):
        super().__init__()
        self.power = power  # plant capacity (MW)
        self.cost = cost  # cost €/MWh for production
        self.round_manager = round_manager
        self.planned_energy_production = 0.0  # planned energy production (MWh)
        self.done = False
        self.total_supply = 0.0  # planned total supply this time step
        self.demand = demand
        self.round_demand = 0.0
        self.admin = False  # this is only needed for initialization purposes
                            # its not needed if i send a random message which the initial admin will be chosen from
        
        
    def broadcast_message(self, msg_type, message_content, admin):
        for neighbor in self.neighbors:
            self.schedule_instant_message(
                Message(msg_type, message_content, admin).proposal, neighbor)
            
    def on_ready(self):
        print(self.addr, " is starting the protocol loop.")
        asyncio.create_task(self.protocol_loop())    

    async def protocol_loop(self):
        self.done = False
        while self.done == False:
            # 1 - wait for round to start
            await self.round_manager.wait_round_start()
            
            
            self.round_demand = self.demand[self.round_manager.get_round_count()]
            
            # choose next agent; admin agent makes next decision
            if self.admin == True:
                next_admin = random.choice(self.neighbors)

                # 2 - broadcast proposal to neighbors
                # pick a random multiple of 0.25 not exceeding self.power
                max_steps = int(self.power / 0.25)
                if max_steps <= 0:
                    self.planned_energy_production = 0.0
                else:
                    self.planned_energy_production = random.randint(0, max_steps) * 0.25
                self.broadcast_message("PROPOSAL", self.planned_energy_production,
                                    next_admin)
                self.admin = False
            # 4 - tell round manager that I am done with this round
            if self.done == True:
                #TODO if the demand is not met yet, we need to modify this algorithm (or e.g. restart (many) it)
                await self.round_manager.agent_step_done()
                
            
            await self.round_manager.wait_round_end()

    def handle_message(self, content, meta):
        content = content
        print(f"PlantAgent received message: {content}")
    # PROPOSAL message from another agent
        if content["message_type"] == "PROPOSAL":
            # update total supply
            self.total_supply += float(getattr(content, "mwhs", 0.0))
            if content["admin"] == self.addr:
                self.admin = True
            
            
            if self.total_supply == self.round_demand:
                self.demand_is_met()
                self.done = True
                
            # if demand is not met yet
            if self.total_supply < self.round_demand:
                # if i can produce more
                if (self.round_demand - self.total_supply) >= (self.power - self.planned_energy_production):
                    self.make_offer()
                                                                                    

    
                
                
    
    # REQUEST message from battery after demand is met
        if content["message_type"] == "REQUEST FROM BATTERY":
            # answer with an offer to charge the battery
            requested = float(getattr(content, "mwhs", 0.0))
            remaining_capacity = max(0.0, self.power - self.planned_energy_production)
            allocated_mwh = min(requested, remaining_capacity)
            self.broadcast_message("OFFER FROM PLANT", allocated_mwh, content["admin"])
            
            
    def check_done(self):
        # PlantAgent doesn't want to participate anymore this round
        if self.planned_energy_production == self.power:
            self.broadcast_message("IM OUT", None, self.neighbors()[1])  # set battery as admin
            self.done = True
            
            
            
            
            
    def demand_is_met(self):
            self.done = True
            self.broadcast_message("DEMAND MET", None, self.neighbors[1])     # set battery as admin
                # because negotiation goes back and forth between random PlantAgent and battery
    def make_offer(self):
            # make an offer to produce more energy
            remaining_capacity = max(0.0, self.power - self.planned_energy_production)
            if remaining_capacity <= 0.0:
                additional_production = 0.0
            else:
                max_steps = int(remaining_capacity / 0.25)
                additional_production = random.randint(0, max_steps) * 0.25
            next_admin = random.choice(self.neighbors)
            self.planned_energy_production += additional_production
            self.broadcast_message("PROPOSAL", additional_production, next_admin)  
            

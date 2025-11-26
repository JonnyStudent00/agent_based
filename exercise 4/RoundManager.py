import asyncio
import mango


class RoundManager:

    def __init__(self, agent_count: int=3):
        self.agent_count = agent_count
        self.round_event = asyncio.Event()
        self.round_done_event = asyncio.Event()
        self._finished_this_round = 0
        self._lock = asyncio.Lock()
        self.round_count = 0

    async def wait_round_start(self):
        """Agents call this at the start of every round."""
        await self.round_event.wait()

    async def agent_step_done(self):
        """Agents call this at the end of their round logic."""
        async with self._lock:
            self._finished_this_round += 1
            if self._finished_this_round == self.agent_count:
                # Last agent to finish this round
                self._finished_this_round = 0
                self.round_event.clear()
                self.round_done_event.set()

    async def wait_round_end(self):
        """Main loop waits for all agents to finish the round."""
        await self.round_done_event.wait()
        self.round_done_event.clear()
        self.round_count +=1 
        
    def get_round_count(self):
        return self.round_count
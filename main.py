import discord
from discord.ext import commands
import os
from dotenv import load_dotenv
from pathlib import Path

load_dotenv()

token = os.getenv("DISCORD_TOKEN")

p = Path('.')
py_files = list(p.glob('cogs/**/*.py'))
cogs = [str(f).replace('.py', '').replace('\\', '.').replace('/', '.').replace('cogs.', '') for f in py_files]

class MonBot(commands.Bot):
    async def setup_hook(self):
        for extension in cogs:
            await self.load_extension(f'cogs.{extension}')

intents = discord.Intents.all()
bot = MonBot(command_prefix="/", intents = intents)

@bot.event
async def on_ready():
  print(f"Connecté en tant que {bot.user}")
  opus_path = Path(discord.__file__).parent / "bin" / "libopus-0.x64.dll"
  try:
    discord.opus.load_opus(str(opus_path))
    print("Opus chargé :", discord.opus.is_loaded())
  except Exception as e:
      print("Erreur Opus :", repr(e))
  
  try:
    synced = await bot.tree.sync()
    print(f"{len(synced)} commande(s) synchronisée(s)")
  except Exception as e:
    print(e)

bot.run(token)
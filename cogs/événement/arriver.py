import discord
import os
from PIL import Image, ImageDraw, ImageFont

from discord.ext import commands
from pathlib import Path

class ArriverCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def circle_avatar(self, member: discord.Member):
        path_user = Path(f"./images/results/{member.name}.png")
        await member.display_avatar.replace(size=256, format="png").save(path_user)

        user_avatar =  Image.open(path_user).convert("RGBA")

        width, height = user_avatar.size
        size = min(width, height)

        mask = Image.new('L', (size, size), 0)
        draw = ImageDraw.Draw(mask)

        draw.ellipse((0, 0, size, size), fill=255)

        left = (width - size) // 2
        top = (height - size) // 2
        right = left + size
        bottom = top + size
        avatar = user_avatar.crop((left, top, right, bottom))

        avatar.putalpha(mask)

        avatar.save(path_user, 'PNG')

        return path_user

    async def image_arriver_cree(self, path_user, member: discord.Member):
        path_image = Path("./images/results/arriver.png")
        arriver_image = Image.open("./images/models/arriver.png")
        draw =ImageDraw.Draw(arriver_image)
        font = ImageFont.load_default()
        avatar = Image.open(path_user)

        largeur_image, longeur_image = arriver_image.size
        largeur_user, longeur_user = avatar.size

        box_avatar = (largeur_image//2-largeur_user,longeur_image//2-longeur_user//2)
        arriver_image.paste(avatar,box_avatar,avatar)

        draw.text((largeur_image//2, largeur_image//2),member.name, fill=(255,255,255), font=font)

        arriver_image.save(path_image, 'PNG')

    @commands.Cog.listener()
    async def on_member_join(self, member : discord.Member):
        path_user = await self.circle_avatar(member)
        await self.image_arriver_cree(path_user, member)
        image_arriver = discord.File("./images/results/arriver.png")

        channel = member.guild.get_channel(1562765027327483934)

        await channel.send(file=image_arriver)
        return

async def setup(bot):
    await bot.add_cog(ArriverCog(bot))
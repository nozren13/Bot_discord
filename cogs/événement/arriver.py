import discord
import os
from PIL import Image, ImageDraw, ImageFont
from io import BytesIO

from discord.ext import commands

class ArriverCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.channel_bienvenue = 1584574581744603267
        self.path = "./images/results/"
        self.path_err = "./images/err/Erreur.png"

    async def circle_avatar(self, member: discord.Member):
        path_user = self.path+f"{member.name}.png"
        avatar_bytes = await member.display_avatar.replace(size=256, format="png").read() # Sauvegarde l'avatar dans le chemin utilisé 

        user_avatar =  Image.open(BytesIO(avatar_bytes)).convert("RGBA") if member.avatar is not None else Image.open(self.path_err).resize(256) # Récupere l'avatar

        width, height = user_avatar.size # Récupere la taille
        size = min(width, height)

        mask = Image.new('L', (size, size), 0) # Crée un masque
        draw = ImageDraw.Draw(mask) 

        draw.ellipse((0, 0, size, size), fill=255)

        gauche = (width - size) // 2
        haut = (height - size) // 2
        droite = gauche + size
        bas = haut + size
        avatar = user_avatar.crop((gauche, haut, droite, bas))

        avatar.putalpha(mask) 

        avatar.save(path_user, 'PNG') # Sauvegarde l'avatar
        avatar.close # Ferme l'image

        await self.image_arriver_cree(member)

    async def image_arriver_cree(self, member: discord.Member):
        path_image = self.path+"arriver.png"
        path_user = self.path+member.name+".png"
        arriver_image = Image.open("./images/models/arriver.png") if os.path.exists("./images/models/arriver.png") else Image.open(self.path_err) # Récupére le models de l'image 
        draw =ImageDraw.Draw(arriver_image)
        font = ImageFont.load_default(40) # Récupere le police d'écriture
        avatar = Image.open(path_user) if os.path.exists(path_user) else Image.open(self.path_err) # Récupere l'avatar 

        largeur_image, longeur_image = arriver_image.size
        largeur_user, longeur_user = avatar.size

        # Placé l'avatar sur l'image
        box_avatar = (largeur_image//2-largeur_user//2,longeur_image//2-longeur_user)
        arriver_image.paste(avatar,box_avatar,avatar)
        # Placé le text sur l'image 
        gauche_text, haut_text, droite_text, bas_text = draw.textbbox((0,0), "Bienvenue !", font=font ) 
        draw.text((largeur_image//2-(droite_text-gauche_text)//2, longeur_image//2+longeur_image//4-(bas_text-haut_text)*2), "Bienvenue !", fill=(255,255,255), font=font)
        gauche_user, haut_user, droite_user, bas_user = draw.textbbox((0,0), member.name, font=font)
        draw.text((largeur_image//2-(droite_user-gauche_user)//2, longeur_image//2+(bas_user-haut_user)+longeur_image//4-(bas_text-haut_text)*2),member.name, fill=(255,255,255), font=font)

        arriver_image.save(path_image, 'PNG')
        avatar.close
        os.remove(path_user) # Supprime l'image 

    @commands.Cog.listener()
    async def on_member_join(self, member : discord.Member):
        channel = member.guild.get_channel(self.channel_bienvenue)

        await self.circle_avatar(member)
        image_arriver = discord.File("./images/results/arriver.png")

        text = (
            f"Bienvenue à toi cher {member.mention} ! \n" 
            "J'éspére que tu te plaira au sein du serveur."
            )

        await channel.send(text, file=image_arriver)
        return

async def setup(bot):
    await bot.add_cog(ArriverCog(bot))
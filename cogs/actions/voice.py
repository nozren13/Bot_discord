import sys
import asyncio
import subprocess
from collections import deque
from pathlib import Path

import yt_dlp
import discord
from discord import app_commands
from discord.ext import commands

RACINE = Path(__file__).resolve().parent.parent.parent
FFMPEG = RACINE / "bin" / "ffmpeg" / "ffmpeg.exe"


class VoiceAction(commands.Cog):

    def __init__(self, bot):
        self.bot = bot
        self.song_queues = {}

    def _extract(self, query):
        ydl_opts = {"format": "bestaudio/best", "noplaylist": True}
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            return ydl.extract_info(query, download=False)

    async def search_ytdlp_async(self, query):
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(None, self._extract, query)

    @app_commands.command(name="play", description="Play a song or add it to the queue.")
    @app_commands.describe(song_query="Search query")
    async def play(self, interaction: discord.Interaction, song_query: str):
        await interaction.response.defer()

        if interaction.user.voice is None:
            await interaction.followup.send("You must be in a voice channel.")
            return
        voice_channel = interaction.user.voice.channel

        try:
            results = await self.search_ytdlp_async("ytsearch1:" + song_query)
        except yt_dlp.utils.DownloadError as e:
            print(e)
            await interaction.followup.send("Search failed.")
            return

        tracks = results.get("entries")
        if not tracks:
            await interaction.followup.send("No results found.")
            return

        video_url = tracks[0]["webpage_url"]
        title = tracks[0].get("title", "Untitled")

        voice_client = interaction.guild.voice_client
        if voice_client is None:
            voice_client = await voice_channel.connect()
        elif voice_channel != voice_client.channel:
            await voice_client.move_to(voice_channel)

        guild_id = interaction.guild_id
        self.song_queues.setdefault(guild_id, deque()).append((video_url, title))

        if voice_client.is_playing() or voice_client.is_paused():
            await interaction.followup.send(f"Added to queue: **{title}**")
        else:
            await interaction.followup.send(f"Loading: **{title}**")
            await self.play_next_song(voice_client, guild_id, interaction.channel)

    async def play_next_song(self, voice_client, guild_id, channel):
        if not voice_client.is_connected():
            return

        # Another song already started
        if voice_client.is_playing() or voice_client.is_paused():
            return

        queue = self.song_queues.get(guild_id)
        if not queue:
            await voice_client.disconnect()
            return

        video_url, title = queue.popleft()

        # yt-dlp downloads the audio and sends it to FFmpeg (avoids the 403)
        process = subprocess.Popen(
            [sys.executable, "-m", "yt_dlp", "-f", "bestaudio/best",
             "--no-playlist", "-q", "-o", "-", video_url],
            stdout=subprocess.PIPE,
        )

        source = discord.FFmpegOpusAudio(
            process.stdout,
            pipe=True,
            executable=str(FFMPEG),
            bitrate=96,
            options="-vn",
        )

        def after_play(error):
            process.kill()
            process.wait()
            if error:
                print(f"Error playing {title}: {error}")
            asyncio.run_coroutine_threadsafe(
                self.play_next_song(voice_client, guild_id, channel), self.bot.loop
            )

        voice_client.play(source, after=after_play)
        await channel.send(f"Now playing: **{title}**")

    @app_commands.command(name="skip", description="Skips the current playing song")
    async def skip(self, interaction: discord.Interaction):
        voice_client = interaction.guild.voice_client
        if voice_client and (voice_client.is_playing() or voice_client.is_paused()):
            voice_client.stop()
            await interaction.response.send_message("Skipped the current song.")
        else:
            await interaction.response.send_message("Not playing anything to skip.")

    @app_commands.command(name="pause", description="Pause the currently playing song.")
    async def pause(self, interaction: discord.Interaction):
        voice_client = interaction.guild.voice_client
        if voice_client is None:
            return await interaction.response.send_message("I'm not in a voice channel.")
        if not voice_client.is_playing():
            return await interaction.response.send_message("Nothing is currently playing.")
        voice_client.pause()
        await interaction.response.send_message("Playback paused!")

    @app_commands.command(name="resume", description="Resume the currently paused song.")
    async def resume(self, interaction: discord.Interaction):
        voice_client = interaction.guild.voice_client
        if voice_client is None:
            return await interaction.response.send_message("I'm not in a voice channel.")
        if not voice_client.is_paused():
            return await interaction.response.send_message("I'm not paused right now.")
        voice_client.resume()
        await interaction.response.send_message("Playback resumed!")

    @app_commands.command(name="stop", description="Stop playback and clear the queue.")
    async def stop(self, interaction: discord.Interaction):
        voice_client = interaction.guild.voice_client
        if not voice_client or not voice_client.is_connected():
            return await interaction.response.send_message("I'm not connected to any voice channel.")

        await interaction.response.defer()
        self.song_queues.pop(interaction.guild_id, None)
        if voice_client.is_playing() or voice_client.is_paused():
            voice_client.stop()
        await voice_client.disconnect()
        await interaction.followup.send("Stopped playback and disconnected!")


async def setup(bot):
    await bot.add_cog(VoiceAction(bot))
import discord
from discord.ext import commands, tasks
import os
import json
import datetime
import yt_dlp
from google import genai
from google.genai import types
from dotenv import load_dotenv

# 1. INITIALIZATION
load_dotenv()
DISCORD_TOKEN = os.getenv('MTQ2NTY4MjU4OTIyMTI1NzI5Nw.GFoTsl.CWaD8z21aWm0n6a9JMXZPcG5n-D8ZeiBB3qHUs')
GEMINI_API_KEY = os.getenv('AIzaSyCk4G1Ivkonenp27p5FhqmUbKlBbnO3b58')

client = genai.Client(api_key=GEMINI_API_KEY)
bot = commands.Bot(command_prefix="!", intents=discord.Intents.all())

# 2. DATA PERSISTENCE (Saving Levels)
def load_data():
    if os.path.exists('levels.json'):
        with open('levels.json', 'r') as f:
            return json.load(f)
    return {}

def save_data(data):
    with open('levels.json', 'w') as f:
        json.dump(data, f, indent=4)

user_levels = load_data()
last_msg_time = datetime.datetime.now()

# Music Config
YDL_OPTIONS = {'format': 'bestaudio', 'noplaylist': 'True'}
FFMPEG_OPTIONS = {'before_options': '-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5', 'options': '-vn'}

# 3. EVENTS
@bot.event
async def on_ready():
    print(f'🌟 {bot.user} is now GOD-MODE active!')
    auto_revive_chat.start()

@bot.event
async def on_message(message):
    global last_msg_time
    if message.author.bot: return
    last_msg_time = datetime.datetime.now()

    # --- SAVE XP & LEVEL ---
    uid = str(message.author.id)
    if uid not in user_levels:
        user_levels[uid] = {"name": message.author.name, "xp": 0, "level": 1}
    
    user_levels[uid]["xp"] += 10
    if user_levels[uid]["xp"] >= (user_levels[uid]["level"] * 100):
        user_levels[uid]["level"] += 1
        await message.channel.send(f"🔥 **{message.author.name}** just hit **Level {user_levels[uid]['level']}**! No cap!")
    
    save_data(user_levels) # Save to file instantly

    # --- GEMINI AI CHAT ---
    if bot.user.mentioned_in(message) or isinstance(message.channel, discord.DMChannel):
        async with message.channel.typing():
            content_parts = [message.content.replace(f'<@!{bot.user.id}>', '').strip()]
            
            if message.attachments:
                for attachment in message.attachments:
                    img_data = await attachment.read()
                    content_parts.append(types.Part.from_bytes(data=img_data, mime_type=attachment.content_type))

            response = client.models.generate_content(
                model="gemini-3-flash",
                contents=content_parts,
                config=types.GenerateContentConfig(
                    system_instruction="You are a mix of an expert problem solver and a meme-loving friend. Use emojis. Use Google Search for news.",
                    tools=[types.Tool(google_search=types.GoogleSearch())]
                )
            )
            await message.reply(response.text)

    await bot.process_commands(message)

# 4. COMMANDS (Music, Rank, Leaderboard)
@bot.command()
async def play(ctx, *, search):
    if not ctx.author.voice: return await ctx.send("Join VC first!")
    vc = ctx.voice_client or await ctx.author.voice.channel.connect()
    async with ctx.typing():
        with yt_dlp.YoutubeDL(YDL_OPTIONS) as ydl:
            info = ydl.extract_info(f"ytsearch:{search}", download=False)['entries'][0]
            source = await discord.FFmpegOpusAudio.from_probe(info['url'], **FFMPEG_OPTIONS)
            vc.play(source)
    await ctx.send(f"🎵 Playing: **{info['title']}**")

@bot.command()
async def leaderboard(ctx):
    sorted_users = sorted(user_levels.items(), key=lambda x: x[1]['xp'], reverse=True)
    embed = discord.Embed(title="🏆 TOP 10 LEGENDS", color=discord.Color.purple())
    for i, (user_id, data) in enumerate(sorted_users[:10], 1):
        embed.add_field(name=f"{i}. {data['name']}", value=f"Lvl {data['level']} | {data['xp']} XP", inline=False)
    await ctx.send(embed=embed)

@tasks.loop(hours=1)
async def auto_revive_chat():
    if (datetime.datetime.now() - last_msg_time).total_seconds() > 3600:
        for guild in bot.guilds:
            if guild.system_channel:
                res = client.models.generate_content(model="gemini-3-flash", contents=["Make a funny viral-style post for Discord."])
                await guild.system_channel.send(f"🤖 **Meme Alert:** {res.text}")

bot.run(DISCORD_TOKEN)
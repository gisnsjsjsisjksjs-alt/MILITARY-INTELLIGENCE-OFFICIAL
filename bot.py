import os
import discord
from discord.ext import commands

MAIN_GUILD_ID = 1583494247942983753
MAIN_GUILD = discord.Object(id=MAIN_GUILD_ID)

ANNOUNCEMENTS_CHANNEL_ID = int(os.getenv("ANNOUNCEMENTS_CHANNEL_ID", "1583583741358383125"))
DRAFT_CHANNEL_ID = int(os.getenv("DRAFT_CHANNEL_ID", "1585824833969856532"))

intents = discord.Intents.default()
intents.message_content = True  # لازم يكون مفعّل في Discord Developer Portal

bot = commands.Bot(command_prefix="!", intents=intents)
sent_startup_notice = False


def build_mird_embed(title: str, body: str) -> discord.Embed:
    embed = discord.Embed(
        title=title,
        description=body,
        color=discord.Color.dark_red(),
    )
    embed.set_footer(text="MIRD Command • Official Dispatch")
    return embed


async def get_channel_safe(channel_id: int):
    if channel_id == 0:
        return None
    channel = bot.get_channel(channel_id)
    if channel is None:
        try:
            channel = await bot.fetch_channel(channel_id)
        except Exception as e:
            print(f"Failed to fetch channel {channel_id}: {e}")
            return None
    return channel


@bot.event
async def on_ready():
    global sent_startup_notice

    # مسح أي أوامر قديمة (عامة أو خاصة بالسيرفر)
    try:
        bot.tree.clear_commands(guild=None)
        await bot.tree.sync()
        bot.tree.clear_commands(guild=MAIN_GUILD)
        await bot.tree.sync(guild=MAIN_GUILD)
    except Exception as e:
        print(f"Command clear warning: {e}")

    # رسالة بداية واحدة فقط بدون تكرار
    if not sent_startup_notice:
        announcements = await get_channel_safe(ANNOUNCEMENTS_CHANNEL_ID)
        if announcements:
            await announcements.send(
                embed=build_mird_embed(
                    "MIRD // CHANNEL ONLINE",
                    "تم تفعيل قناة البث الرسمية. سيتم نشر التوجيهات الجديدة فور إرسالها.",
                )
            )
        sent_startup_notice = True

    print(f"Online as {bot.user} | Draft: {DRAFT_CHANNEL_ID} -> Announcements: {ANNOUNCEMENTS_CHANNEL_ID}")


@bot.event
async def on_message(message: discord.Message):
    if message.author.bot:
        return

    if message.channel.id == DRAFT_CHANNEL_ID:
        content = message.content.

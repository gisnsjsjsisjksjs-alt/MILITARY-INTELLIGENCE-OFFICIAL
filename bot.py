import os
import discord
from discord.ext import commands

MAIN_GUILD_ID = 1583494247942983753
MAIN_GUILD = discord.Object(id=MAIN_GUILD_ID)

ANNOUNCEMENTS_CHANNEL_ID = int(os.getenv("ANNOUNCEMENTS_CHANNEL_ID", "0"))
DRAFT_CHANNEL_ID = int(os.getenv("DRAFT_CHANNEL_ID", "1585824833969856532"))

intents = discord.Intents.default()
intents.message_content = True  # فعّلها في Discord Developer Portal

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
        channel = await bot.fetch_channel(channel_id)
    return channel


@bot.event
async def on_ready():
    global sent_startup_notice

    # مسح أي أوامر قديمة
    bot.tree.clear_commands(guild=None)
    await bot.tree.sync()
    bot.tree.clear_commands(guild=MAIN_GUILD)
    await bot.tree.sync(guild=MAIN_GUILD)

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

    print(f"Online as {bot.user}")


@bot.event
async def on_message(message: discord.Message):
    if message.author.bot:
        return

    if DRAFT_CHANNEL_ID != 0 and message.channel.id == DRAFT_CHANNEL_ID:
        announcements = await get_channel_safe(ANNOUNCEMENTS_CHANNEL_ID)
        if announcements:
            content = message.content.strip()
            if content:
                await announcements.send(
                    embed=build_mird_embed("MIRD // OFFICIAL DISPATCH", content)
                )
                try:
                    await message.add_reaction("✅")
                except discord.Forbidden:
                    pass

    await bot.process_commands(message)


def main():
    token = os.getenv("DISCORD_TOKEN")
    if not token:
        raise RuntimeError("DISCORD_TOKEN is missing in Railway Variables.")
    bot.run(token)


if __name__ == "__main__":
    main()

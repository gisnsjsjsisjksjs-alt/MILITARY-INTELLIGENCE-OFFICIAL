import os
import discord
from discord import app_commands
from discord.ext import commands

MAIN_GUILD_ID = 1583494247942983753
MAIN_GUILD = discord.Object(id=MAIN_GUILD_ID)

ANNOUNCEMENTS_CHANNEL_ID = int(os.getenv("ANNOUNCEMENTS_CHANNEL_ID", "1583583741358383125"))
DRAFT_CHANNEL_ID = int(os.getenv("DRAFT_CHANNEL_ID", "1585824833969856532"))

intents = discord.Intents.default()
bot = commands.Bot(command_prefix="!", intents=intents)


def build_mird_embed(title: str, body: str) -> discord.Embed:
    embed = discord.Embed(
        title=title.strip() or "MIRD // OFFICIAL DISPATCH",
        description=body.strip(),
        color=discord.Color.dark_red(),
    )
    embed.set_footer(text="MIRD Command • Official Dispatch")
    return embed


async def get_channel_safe(channel_id: int):
    channel = bot.get_channel(channel_id)
    if channel is None:
        try:
            channel = await bot.fetch_channel(channel_id)
        except Exception as e:
            print(f"Failed to fetch channel {channel_id}: {e}")
            return None
    return channel


@bot.tree.command(name="dispatch", description="إرسال توجيه رسمي من روم الدرافت إلى announcements")
@app_commands.describe(
    message="نص الإعلان المطلوب نشره",
    title="عنوان اختياري للإعلان (الافتراضي MIRD // OFFICIAL DISPATCH)",
)
async def dispatch(
    interaction: discord.Interaction,
    message: str,
    title: str = "MIRD // OFFICIAL DISPATCH",
):
    if interaction.channel_id != DRAFT_CHANNEL_ID:
        await interaction.response.send_message(
            f"هذا الأمر متاح فقط داخل روم الدرافت <#{DRAFT_CHANNEL_ID}>.",
            ephemeral=True,
        )
        return

    announcements = await get_channel_safe(ANNOUNCEMENTS_CHANNEL_ID)
    if announcements is None:
        await interaction.response.send_message(
            "تعذر الوصول إلى روم announcements. تأكد من الـ ID وصلاحيات البوت.",
            ephemeral=True,
        )
        return

    try:
        await announcements.send(embed=build_mird_embed(title, message))
        await interaction.response.send_message(
            f"تم إرسال الإعلان إلى <#{ANNOUNCEMENTS_CHANNEL_ID}>.",
            ephemeral=True,
        )
    except discord.Forbidden:
        await interaction.response.send_message(
            "البوت لا يملك صلاحية الإرسال في روم announcements.",
            ephemeral=True,
        )
    except Exception as e:
        await interaction.response.send_message(
            f"حدث خطأ أثناء الإرسال: {e}",
            ephemeral=True,
        )


@bot.event
async def on_ready():
    # مزامنة الأمر مباشرة على السيرفر الأساسي لظهوره بسرعة
    bot.tree.copy_global_to(guild=MAIN_GUILD)
    await bot.tree.sync(guild=MAIN_GUILD)
    print(f"Online as {bot.user} | /dispatch synced to {MAIN_GUILD_ID}")


def main():
    token = os.getenv("DISCORD_TOKEN")
    if not token:
        raise RuntimeError("DISCORD_TOKEN is missing in Railway Variables.")
    bot.run(token)


if __name__ == "__main__":
    main()

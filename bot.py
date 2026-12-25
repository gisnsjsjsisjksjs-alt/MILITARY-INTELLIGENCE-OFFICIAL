import os
import discord
from discord import app_commands

TOKEN = os.environ["DISCORD_TOKEN"]

intents = discord.Intents.default()
client = discord.Client(intents=intents)
tree = app_commands.CommandTree(client)


@client.event
async def on_ready():
    await tree.sync()
    print(f"Online as {client.user}")


@tree.command(name="vet", description="Record a recruitment vetting check")
@app_commands.describe(member="Candidate to vet", notes="Vetting notes")
async def vet(interaction: discord.Interaction, member: discord.Member, notes: str):
    embed = discord.Embed(title="MIRD // VETTING RECORD", color=discord.Color.dark_blue())
    embed.add_field(name="Subject", value=member.mention, inline=False)
    embed.add_field(name="Notes", value=notes, inline=False)
    embed.set_footer(text=f"By {interaction.user}")
    await interaction.response.send_message(embed=embed)


@tree.command(name="report", description="Submit a S.A.L.U.T.E. field report")
@app_commands.describe(summary="Report details")
async def report(interaction: discord.Interaction, summary: str):
    embed = discord.Embed(title="MIRD // FIELD REPORT", color=discord.Color.gold())
    embed.add_field(name="Summary", value=summary, inline=False)
    embed.set_footer(text=f"Reported by {interaction.user}")
    await interaction.response.send_message(embed=embed)


@tree.command(name="directive", description="Publish an official MIRD directive")
@app_commands.describe(title="Directive title", body="Directive text")
async def directive(interaction: discord.Interaction, title: str, body: str):
    embed = discord.Embed(title=f"MIRD // DIRECTIVE: {title}", description=body, color=discord.Color.red())
    embed.set_footer(text=f"Issued by {interaction.user}")
    await interaction.response.send_message(embed=embed)


client.run(TOKEN)

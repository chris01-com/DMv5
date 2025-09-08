"""
Rank progress commands for checking requirements
"""

import discord
from discord.ext import commands
from discord import app_commands
import logging
from bot.utils import create_success_embed, create_error_embed, create_info_embed, Colors

logger = logging.getLogger(__name__)

def setup_rank_progress_commands(bot, database, leaderboard_manager):
    """Setup rank progress checking commands"""

    @bot.tree.command(name='check_rank_requirements', description='Check your progress towards a specific rank')
    @app_commands.describe(
        rank="The rank you want to check requirements for"
    )
    @app_commands.choices(rank=[
        app_commands.Choice(name="Primordial Demon (2000 points)", value="1382602945752727613"),
        app_commands.Choice(name="Divine Demon (1500 points)", value="1391059979167072286"),
        app_commands.Choice(name="Ancient Demon (1250 points)", value="1391060071189971075"),
        app_commands.Choice(name="Arch Demon (750 points)", value="1268528848740290580"),
        app_commands.Choice(name="True Demon (500 points)", value="1308823860740624384"),
        app_commands.Choice(name="Great Demon (350 points)", value="1391059841505689680"),
        app_commands.Choice(name="Upper Demon (200 points)", value="1308823565881184348"),
        app_commands.Choice(name="Lower Demon (100 points)", value="1266826177163694181"),
    ])
    async def check_rank_requirements(interaction: discord.Interaction, rank: str):
        """Check your progress towards a specific rank"""
        try:
            from bot.utils import ENHANCED_RANK_REQUIREMENTS
            from bot.rank_validator import RankValidator

            # Convert rank string to role ID
            try:
                role_id = int(rank)
            except ValueError:
                embed = create_error_embed("Invalid Rank", "The selected rank is not valid.")
                await interaction.response.send_message(embed=embed, ephemeral=True)
                return

            if role_id not in ENHANCED_RANK_REQUIREMENTS:
                embed = create_error_embed("Invalid Rank", "The selected rank is not available.")
                await interaction.response.send_message(embed=embed, ephemeral=True)
                return

            # Find the target Discord role
            target_role = interaction.guild.get_role(role_id)
            if not target_role:
                embed = create_error_embed(
                    "Role Not Found", 
                    f"The Discord role was not found on this server."
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                return

            # Check if user already has this specific role
            if target_role in interaction.user.roles:
                embed = create_info_embed(
                    "Already Have This Rank",
                    f"You already have the **{target_role.name}** role!",
                    "You can check requirements for higher ranks."
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                return

            # Get user's current points
            user_data = await leaderboard_manager.get_user_stats(interaction.guild.id, interaction.user.id)
            current_points = user_data.get('points', 0) if user_data else 0

            # Get rank validation and progress
            rank_validator = RankValidator(database)
            member_role_ids = [role.id for role in interaction.user.roles]

            is_valid, validation_errors = await rank_validator.validate_rank_requirements(
                interaction.user.id, interaction.guild.id, role_id, member_role_ids, current_points
            )

            progress_summary = await rank_validator.get_rank_progress_summary(
                interaction.user.id, interaction.guild.id, role_id, member_role_ids, current_points
            )

            # Create response embed
            if is_valid:
                embed = create_success_embed(
                    f"Ready for {target_role.name}!",
                    "You meet all requirements for this rank.",
                    f"You can now use `/getrank` to request this promotion.\n\n{progress_summary}"
                )
            else:
                embed = create_info_embed(
                    f"Progress towards {target_role.name}",
                    "Here's what you need to complete:",
                    f"**Missing Requirements:**\n" + "\n".join(f"• {error}" for error in validation_errors) + f"\n\n{progress_summary}"
                )

            await interaction.response.send_message(embed=embed, ephemeral=True)

        except Exception as e:
            logger.error(f"Error in check_rank_requirements: {e}")
            embed = create_error_embed("Command Error", f"An error occurred: {str(e)}")
            await interaction.response.send_message(embed=embed, ephemeral=True)

    @bot.tree.command(name='my_rank_progress', description='See your current rank and progress towards the next rank')
    async def my_rank_progress(interaction: discord.Interaction):
        """Show user's current rank and progress to next rank"""
        try:
            from bot.utils import get_rank_title_by_points, create_info_embed, get_next_rank_info, create_error_embed

            # Get user's current points and rank with better error handling
            try:
                user_data = await leaderboard_manager.get_user_stats(interaction.guild.id, interaction.user.id)
                if user_data:
                    current_points = user_data.get('points', 0)
                    server_position = user_data.get('rank', 'Unranked')
                else:
                    current_points = 0
                    server_position = 'Unranked'
            except Exception as db_error:
                logger.error(f"Database error in my_rank_progress: {db_error}")
                current_points = 0
                server_position = 'Unranked'

            current_rank_title = get_rank_title_by_points(current_points, interaction.user)

            embed = create_info_embed(
                "📊 Your Rank Progress",
                f"**{interaction.user.display_name}**'s current standing in the Heavenly Demon Sect"
            )

            # Current status section
            status_value = (
                f"**▸ Current Rank:** {current_rank_title}\n"
                f"**▸ Points:** {current_points:,}\n"
                f"**▸ Server Position:** #{server_position}"
            )

            embed.add_field(
                name="━━━━━━━━━ Current Status ━━━━━━━━━",
                value=status_value,
                inline=False
            )

            # Get next rank using the advancement system
            try:
                next_rank_info = get_next_rank_info(current_points, interaction.user)
                
                if next_rank_info.get('max_rank_message'):
                    embed.add_field(
                        name="━━━━━━━━━ Achievement Complete ━━━━━━━━━",
                        value=next_rank_info['max_rank_message'],
                        inline=False
                    )
                else:
                    embed.add_field(
                        name="━━━━━━━━━ Advancement Path ━━━━━━━━━",
                        value=f"**Target Rank:** {next_rank_info['next_rank']}\n**Points Required:** {next_rank_info['points_needed']}",
                        inline=False
                    )
            except Exception as rank_error:
                logger.error(f"Error getting next rank info: {rank_error}")
                embed.add_field(
                    name="━━━━━━━━━ Advancement Path ━━━━━━━━━",
                    value="**Status:** Unable to calculate advancement path",
                    inline=False
                )

            embed.set_thumbnail(url=interaction.user.display_avatar.url)

            await interaction.response.send_message(embed=embed, ephemeral=True)

        except Exception as e:
            logger.error(f"Error in my_rank_progress: {e}")
            embed = create_error_embed("Command Error", "Failed to retrieve your statistics. Please try again later.")
            await interaction.response.send_message(embed=embed, ephemeral=True)
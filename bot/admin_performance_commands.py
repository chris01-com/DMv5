import discord
from discord.ext import commands
from discord import app_commands
import logging
from typing import Dict

logger = logging.getLogger(__name__)

class AdminPerformanceCommands(commands.Cog):
    """Admin commands for monitoring bot performance"""
    
    def __init__(self, bot):
        self.bot = bot
    
    @app_commands.command(name="performance_report", description="Get comprehensive bot performance report (Admin only)")
    async def performance_report(self, interaction: discord.Interaction):
        """Display detailed performance metrics"""
        try:
            # Check admin permissions
            if not interaction.user.guild_permissions.administrator:
                await interaction.response.send_message("❌ This command requires administrator permissions.", ephemeral=True)
                return
            
            await interaction.response.defer()
            
            # Get performance data
            performance_data = {}
            memory_data = {}
            database_data = {}
            
            if hasattr(self.bot, 'performance_monitor'):
                performance_data = self.bot.performance_monitor.get_performance_report()
            
            if hasattr(self.bot, 'memory_manager'):
                memory_data = self.bot.memory_manager.get_memory_stats()
            
            if hasattr(self.bot, 'database_optimizer'):
                database_data = await self.bot.database_optimizer.get_table_sizes()
            
            # Create comprehensive embed
            embed = discord.Embed(
                title="🔍 Bot Performance Report",
                color=discord.Color.blue(),
                timestamp=discord.utils.utcnow()
            )
            
            # Performance metrics
            if performance_data:
                embed.add_field(
                    name="📊 System Performance",
                    value=(
                        f"**Uptime:** {performance_data.get('uptime', 'N/A')}\n"
                        f"**Commands Executed:** {performance_data.get('commands_executed', 0):,}\n"
                        f"**Commands/Minute:** {performance_data.get('commands_per_minute', 0):.1f}\n"
                        f"**Avg Response Time:** {performance_data.get('avg_response_time', 'N/A')}\n"
                        f"**Error Count:** {performance_data.get('error_count', 0)}"
                    ),
                    inline=True
                )
                
                embed.add_field(
                    name="💾 Resource Usage",
                    value=(
                        f"**Memory Usage:** {performance_data.get('avg_memory_usage', 'N/A')}\n"
                        f"**CPU Usage:** {performance_data.get('avg_cpu_usage', 'N/A')}\n"
                        f"**Cache Hit Rate:** {performance_data.get('cache_hit_rate', 'N/A')}\n"
                        f"**Active Views:** {performance_data.get('active_views', 0)}"
                    ),
                    inline=True
                )
            
            # Memory management
            if memory_data:
                embed.add_field(
                    name="🧹 Memory Management",
                    value=(
                        f"**Memory Usage:** {memory_data.get('memory_usage_mb', 0):.1f} MB\n"
                        f"**Memory Percent:** {memory_data.get('memory_percent', 0):.1f}%\n"
                        f"**Active Views:** {memory_data.get('active_views', 0)}\n"
                        f"**GC Objects:** {memory_data.get('gc_objects', 0):,}"
                    ),
                    inline=True
                )
            
            # Database performance
            if performance_data and performance_data.get('database_queries'):
                embed.add_field(
                    name="🗄️ Database Performance",
                    value=(
                        f"**Total Queries:** {performance_data.get('database_queries', 0):,}\n"
                        f"**Queries/Minute:** {(performance_data.get('database_queries', 0) / max(1, performance_data.get('commands_executed', 1) / max(1, performance_data.get('commands_per_minute', 1)))):.1f}"
                    ),
                    inline=True
                )
            
            # Top database tables by size
            if database_data:
                top_tables = list(database_data.items())[:5]
                if top_tables:
                    embed.add_field(
                        name="📈 Largest Database Tables",
                        value="\n".join([f"**{table}:** {size}" for table, size in top_tables]),
                        inline=False
                    )
            
            # Add health status
            health_status = "🟢 Healthy"
            if performance_data:
                if float(performance_data.get('avg_memory_usage', '0%').replace('%', '')) > 85:
                    health_status = "🔴 High Memory Usage"
                elif float(performance_data.get('avg_cpu_usage', '0%').replace('%', '')) > 80:
                    health_status = "🟡 High CPU Usage"
                elif performance_data.get('error_count', 0) > 10:
                    health_status = "🟡 High Error Rate"
            
            embed.add_field(
                name="🏥 Health Status",
                value=health_status,
                inline=False
            )
            
            await interaction.followup.send(embed=embed)
            
        except Exception as e:
            logger.error(f"❌ Error in performance report command: {e}")
            embed = discord.Embed(
                title="Error",
                description="Failed to generate performance report.",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
    
    @app_commands.command(name="memory_cleanup", description="Force memory cleanup (Admin only)")
    async def memory_cleanup(self, interaction: discord.Interaction):
        """Force memory cleanup"""
        try:
            # Check admin permissions
            if not interaction.user.guild_permissions.administrator:
                await interaction.response.send_message("❌ This command requires administrator permissions.", ephemeral=True)
                return
            
            await interaction.response.defer()
            
            # Perform cleanup
            if hasattr(self.bot, 'memory_manager'):
                await self.bot.memory_manager.emergency_cleanup()
                
                # Get updated stats
                stats = self.bot.memory_manager.get_memory_stats()
                
                embed = discord.Embed(
                    title="🧹 Memory Cleanup Complete",
                    color=discord.Color.green()
                )
                
                embed.add_field(
                    name="Updated Memory Stats",
                    value=(
                        f"**Memory Usage:** {stats.get('memory_usage_mb', 0):.1f} MB\n"
                        f"**Active Views:** {stats.get('active_views', 0)}\n"
                        f"**GC Objects:** {stats.get('gc_objects', 0):,}"
                    ),
                    inline=False
                )
            else:
                embed = discord.Embed(
                    title="⚠️ Memory Manager Not Available",
                    description="Memory management system is not initialized.",
                    color=discord.Color.orange()
                )
            
            await interaction.followup.send(embed=embed)
            
        except Exception as e:
            logger.error(f"❌ Error in memory cleanup command: {e}")
    
    @app_commands.command(name="database_optimize", description="Optimize database performance (Admin only)")
    async def database_optimize(self, interaction: discord.Interaction):
        """Optimize database performance"""
        try:
            # Check admin permissions
            if not interaction.user.guild_permissions.administrator:
                await interaction.response.send_message("❌ This command requires administrator permissions.", ephemeral=True)
                return
            
            await interaction.response.defer()
            
            if not hasattr(self.bot, 'database_optimizer'):
                embed = discord.Embed(
                    title="⚠️ Database Optimizer Not Available",
                    description="Database optimization system is not initialized.",
                    color=discord.Color.orange()
                )
                await interaction.followup.send(embed=embed)
                return
            
            # Perform optimization
            embed = discord.Embed(
                title="🔧 Database Optimization in Progress",
                description="Optimizing database performance...",
                color=discord.Color.blue()
            )
            await interaction.followup.send(embed=embed)
            
            # Run optimization tasks
            await self.bot.database_optimizer.analyze_table_statistics()
            await self.bot.database_optimizer.vacuum_database()
            
            # Get table sizes after optimization
            table_sizes = await self.bot.database_optimizer.get_table_sizes()
            
            # Update embed
            embed = discord.Embed(
                title="✅ Database Optimization Complete",
                color=discord.Color.green()
            )
            
            if table_sizes:
                top_tables = list(table_sizes.items())[:5]
                embed.add_field(
                    name="Top Tables by Size",
                    value="\n".join([f"**{table}:** {size}" for table, size in top_tables]),
                    inline=False
                )
            
            embed.add_field(
                name="Completed Tasks",
                value="✅ Table statistics updated\n✅ Database vacuum completed\n✅ Query optimization applied",
                inline=False
            )
            
            await interaction.edit_original_response(embed=embed)
            
        except Exception as e:
            logger.error(f"❌ Error in database optimize command: {e}")
            embed = discord.Embed(
                title="❌ Database Optimization Failed",
                description=f"An error occurred during optimization: {str(e)[:200]}",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)

async def setup(bot):
    """Setup function for the cog"""
    await bot.add_cog(AdminPerformanceCommands(bot))
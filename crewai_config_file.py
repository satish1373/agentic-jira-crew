#!/usr/bin/env python3
"""
CrewAI Configuration Management
Place this file as: crewai_config.py in your project root directory
"""

import os
from typing import Dict, Any

class CrewAIConfig:
    """Configuration management for CrewAI system"""
    
    def __init__(self):
        # Core API keys
        self.openai_api_key = os.getenv('OPENAI_API_KEY')
        self.github_token = os.getenv('GITHUB_TOKEN')
        self.github_owner = os.getenv('GITHUB_OWNER')
        self.github_repo = os.getenv('GITHUB_REPO')
        self.repl_url = os.getenv('REPL_URL')
        
        # CrewAI specific settings
        self.max_execution_time = int(os.getenv('CREWAI_MAX_EXECUTION_TIME', '300'))  # 5 minutes
        self.max_iterations = int(os.getenv('CREWAI_MAX_ITERATIONS', '5'))
        self.verbose_logging = os.getenv('CREWAI_VERBOSE', 'true').lower() == 'true'
        
        # Agent-specific configurations
        self.agent_configs = {
            'jira_analyst': {
                'max_execution_time': 60,
                'temperature': 0.1,
                'model': 'gpt-4'
            },
            'tech_architect': {
                'max_execution_time': 120,
                'temperature': 0.2,
                'model': 'gpt-4'
            },
            'code_generator': {
                'max_execution_time': 180,
                'temperature': 0.1,
                'model': 'gpt-4'
            },
            'qa_specialist': {
                'max_execution_time': 90,
                'temperature': 0.1,
                'model': 'gpt-4'
            },
            'devops_engineer': {
                'max_execution_time': 120,
                'temperature': 0.1,
                'model': 'gpt-4'
            },
            'product_manager': {
                'max_execution_time': 60,
                'temperature': 0.3,
                'model': 'gpt-4'
            }
        }
    
    def validate_config(self) -> Dict[str, Any]:
        """Validate configuration and return status"""
        issues = []
        
        if not self.openai_api_key:
            issues.append('OPENAI_API_KEY not set')
        
        if not self.github_token:
            issues.append('GITHUB_TOKEN not set')
            
        if not self.github_owner:
            issues.append('GITHUB_OWNER not set')
            
        if not self.github_repo:
            issues.append('GITHUB_REPO not set')
            
        if not self.repl_url:
            issues.append('REPL_URL not set')
        
        return {
            'valid': len(issues) == 0,
            'issues': issues,
            'config_summary': {
                'openai_configured': bool(self.openai_api_key),
                'github_configured': bool(self.github_token and self.github_owner and self.github_repo),
                'repl_configured': bool(self.repl_url),
                'max_execution_time': self.max_execution_time,
                'verbose_logging': self.verbose_logging
            }
        }
    
    def get_agent_config(self, agent_name: str) -> Dict[str, Any]:
        """Get configuration for specific agent"""
        return self.agent_configs.get(agent_name, {
            'max_execution_time': 120,
            'temperature': 0.2,
            'model': 'gpt-4'
        })
    
    def update_agent_config(self, agent_name: str, config_updates: Dict[str, Any]):
        """Update configuration for a specific agent"""
        if agent_name in self.agent_configs:
            self.agent_configs[agent_name].update(config_updates)
        else:
            self.agent_configs[agent_name] = config_updates
    
    def get_all_settings(self) -> Dict[str, Any]:
        """Get all configuration settings"""
        return {
            'api_keys': {
                'openai_configured': bool(self.openai_api_key),
                'github_configured': bool(self.github_token),
            },
            'github_settings': {
                'owner': self.github_owner,
                'repo': self.github_repo,
                'repl_url': self.repl_url
            },
            'execution_settings': {
                'max_execution_time': self.max_execution_time,
                'max_iterations': self.max_iterations,
                'verbose_logging': self.verbose_logging
            },
            'agent_configs': self.agent_configs
        }

# Initialize global config instance
config = CrewAIConfig()

# Convenience function for other modules
def get_config():
    """Get the global configuration instance"""
    return config

# Configuration validation function
def validate_setup():
    """Validate the entire CrewAI setup"""
    validation = config.validate_config()
    
    if validation['valid']:
        print("✅ CrewAI configuration is valid")
        return True
    else:
        print("❌ CrewAI configuration has issues:")
        for issue in validation['issues']:
            print(f"  - {issue}")
        print("\nPlease set these environment variables in Replit Secrets")
        return False

if __name__ == "__main__":
    # Test configuration when run directly
    print("🔧 CrewAI Configuration Test")
    print("=" * 40)
    
    validation = config.validate_config()
    
    if validation['valid']:
        print("✅ Configuration is valid!")
        print("\nConfiguration Summary:")
        for key, value in validation['config_summary'].items():
            print(f"  {key}: {value}")
    else:
        print("❌ Configuration issues found:")
        for issue in validation['issues']:
            print(f"  - {issue}")
        print("\nAdd missing variables to Replit Secrets:")
        print("1. Go to your Replit project")
        print("2. Click the 'Secrets' tab (🔒)")
        print("3. Add the missing environment variables")
    
    print(f"\nAgent configurations loaded: {len(config.agent_configs)}")
    for agent_name in config.agent_configs.keys():
        print(f"  - {agent_name}")

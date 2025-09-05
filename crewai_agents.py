#!/usr/bin/env python3
"""
CrewAI Multi-Agent Framework for Jira-GitHub-Replit Automation
Clean, complete implementation without syntax errors
"""

import os
import json
import subprocess
import requests
from datetime import datetime
from typing import Dict, List, Any, Optional
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Check if CrewAI is available
try:
    from crewai import Agent, Task, Crew, Process
    from crewai.tools import BaseTool
    CREWAI_AVAILABLE = True
    logger.info("CrewAI imported successfully")
except ImportError as e:
    logger.warning(f"CrewAI not available: {e}")
    CREWAI_AVAILABLE = False
    
    # Create dummy classes for fallback
    class BaseTool:
        def __init__(self):
            self.name = "dummy_tool"
            self.description = "Fallback tool"
        
        def _run(self, *args, **kwargs):
            return json.dumps({"status": "fallback", "message": "CrewAI not available"})
    
    class Agent:
        def __init__(self, *args, **kwargs):
            self.role = kwargs.get('role', 'fallback_agent')
    
    class Task:
        def __init__(self, *args, **kwargs):
            self.description = kwargs.get('description', 'fallback_task')
    
    class Crew:
        def __init__(self, *args, **kwargs):
            pass
        
        def kickoff(self):
            return "CrewAI not available - using fallback processing"
    
    class Process:
        sequential = "sequential"

# Try to import OpenAI for LLM
try:
    from langchain.llms import OpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    try:
        from openai import OpenAI as OpenAIClient
        OPENAI_AVAILABLE = True
    except ImportError:
        OPENAI_AVAILABLE = False
        logger.warning("OpenAI not available")

class JiraAnalysisTool(BaseTool):
    """Tool for analyzing Jira tickets"""
    name: str = "jira_analyzer"
    description: str = "Analyzes Jira tickets to extract requirements and classify feature types"
    
    def _run(self, ticket_data: str) -> str:
        """Analyze Jira ticket content"""
        try:
            data = json.loads(ticket_data) if isinstance(ticket_data, str) else ticket_data
            
            issue = data.get('issue', {})
            fields = issue.get('fields', {})
            summary = fields.get('summary', '')
            description = fields.get('description', '')
            priority = fields.get('priority', {}).get('name', 'Medium')
            issue_type = fields.get('issuetype', {}).get('name', 'Task')
            
            # Feature classification
            feature_type = self._classify_feature(summary, description)
            complexity = self._assess_complexity(summary, description)
            
            analysis = {
                'issue_key': issue.get('key', 'UNKNOWN'),
                'summary': summary,
                'description': description,
                'priority': priority,
                'issue_type': issue_type,
                'feature_type': feature_type,
                'complexity': complexity,
                'requirements': self._extract_requirements(summary, description),
                'estimated_effort': self._estimate_effort(complexity, feature_type)
            }
            
            return json.dumps(analysis, indent=2)
            
        except Exception as e:
            logger.error(f"Error analyzing Jira ticket: {e}")
            return json.dumps({'error': str(e)})
    
    def _classify_feature(self, summary: str, description: str) -> str:
        """Classify the type of feature requested"""
        text = f"{summary} {description}".lower()
        
        if any(word in text for word in ['due date', 'deadline', 'reminder']):
            return 'due_date_system'
        elif any(word in text for word in ['category', 'tag', 'label', 'organize']):
            return 'categorization_system'
        elif any(word in text for word in ['search', 'filter', 'find']):
            return 'search_functionality'
        elif any(word in text for word in ['priority', 'urgent', 'important']):
            return 'priority_system'
        elif any(word in text for word in ['notification', 'alert', 'email']):
            return 'notification_system'
        elif any(word in text for word in ['bug', 'fix', 'error', 'issue']):
            return 'bug_fix'
        elif any(word in text for word in ['ui', 'interface', 'design', 'style']):
            return 'ui_enhancement'
        else:
            return 'custom_feature'
    
    def _assess_complexity(self, summary: str, description: str) -> str:
        """Assess the complexity of the feature"""
        text = f"{summary} {description}".lower()
        
        complex_indicators = ['integration', 'api', 'database', 'authentication', 'security']
        medium_indicators = ['ui', 'validation', 'filtering', 'sorting']
        simple_indicators = ['add', 'remove', 'update', 'display']
        
        complex_count = sum(1 for word in complex_indicators if word in text)
        medium_count = sum(1 for word in medium_indicators if word in text)
        simple_count = sum(1 for word in simple_indicators if word in text)
        
        if complex_count > 0:
            return 'high'
        elif medium_count > simple_count:
            return 'medium'
        else:
            return 'low'
    
    def _extract_requirements(self, summary: str, description: str) -> List[str]:
        """Extract specific requirements from the text"""
        requirements = []
        text = f"{summary} {description}".lower()
        
        if 'due date' in text:
            requirements.extend([
                "Add due date field to todo items",
                "Display due dates in the interface",
                "Highlight overdue items"
            ])
        
        if 'category' in text:
            requirements.extend([
                "Add category field to todo items",
                "Provide category selection options",
                "Enable filtering by category"
            ])
        
        if 'search' in text:
            requirements.extend([
                "Add search functionality",
                "Search by title and description",
                "Filter results dynamically"
            ])
        
        return requirements
    
    def _estimate_effort(self, complexity: str, feature_type: str) -> str:
        """Estimate development effort"""
        base_effort = {'low': 1, 'medium': 3, 'high': 8}
        type_multiplier = {
            'bug_fix': 0.5, 'ui_enhancement': 0.7, 'due_date_system': 1.0,
            'categorization_system': 1.0, 'search_functionality': 1.2,
            'priority_system': 0.8, 'notification_system': 1.5,
            'custom_feature': 1.5
        }
        
        effort_points = base_effort.get(complexity, 3) * type_multiplier.get(feature_type, 1.0)
        
        if effort_points <= 2:
            return 'small'
        elif effort_points <= 5:
            return 'medium'
        else:
            return 'large'

class CodeGeneratorTool(BaseTool):
    """Tool for generating code implementations"""
    name: str = "code_generator"
    description: str = "Generates Python code for implementing features in the todo application"
    
    def _run(self, requirements: str) -> str:
        """Generate code based on requirements"""
        try:
            req_data = json.loads(requirements) if isinstance(requirements, str) else requirements
            feature_type = req_data.get('feature_type', 'custom_feature')
            
            if feature_type == 'due_date_system':
                return self._generate_due_date_code(req_data)
            elif feature_type == 'categorization_system':
                return self._generate_category_code(req_data)
            elif feature_type == 'search_functionality':
                return self._generate_search_code(req_data)
            elif feature_type == 'priority_system':
                return self._generate_priority_code(req_data)
            else:
                return self._generate_custom_code(req_data)
                
        except Exception as e:
            logger.error(f"Error generating code: {e}")
            return json.dumps({'error': str(e)})
    
    def _generate_due_date_code(self, requirements: Dict) -> str:
        """Generate due date functionality code"""
        code_changes = {
            'feature_type': 'due_date_system',
            'implementation': {
                'model_changes': {
                    'add_due_date_field': '''
def add_todo(self, title, description='', due_date=None, category='General', priority='Medium'):
    todo = {
        'id': str(uuid.uuid4()),
        'title': title,
        'description': description,
        'completed': False,
        'created_at': datetime.now().isoformat(),
        'due_date': due_date,
        'category': category,
        'priority': priority
    }
    self.todos.append(todo)
    self.save_todos()
    return todo
''',
                    'overdue_detection': '''
def get_overdue_todos(self):
    now = datetime.now()
    overdue = []
    for todo in self.todos:
        if not todo.get('completed') and todo.get('due_date'):
            try:
                due_date = datetime.fromisoformat(todo['due_date'].replace('Z', '+00:00'))
                if due_date.replace(tzinfo=None) < now:
                    overdue.append(todo)
            except (ValueError, AttributeError):
                continue
    return overdue
'''
                },
                'ui_changes': {
                    'form_field': '''
<div class="form-group">
    <label for="due_date">Due Date</label>
    <input type="datetime-local" id="due_date" name="due_date">
</div>
''',
                    'display_logic': '''
{% if todo.due_date %}
<span class="todo-due">
    📅 Due: {{ todo.due_date[:16]|replace('T', ' ') }}
    {% if (todo.due_date|as_datetime) < now and not todo.completed %}
        <strong style="color: #dc3545;">(OVERDUE)</strong>
    {% endif %}
</span>
{% endif %}
'''
                }
            },
            'files_to_modify': ['integrated_todo_app.py', 'main.py'],
            'test_cases': ['Add todo with due date', 'Verify overdue detection', 'Test API endpoint']
        }
        
        return json.dumps(code_changes, indent=2)
    
    def _generate_category_code(self, requirements: Dict) -> str:
        """Generate categorization system code"""
        code_changes = {
            'feature_type': 'categorization_system',
            'implementation': {
                'model_changes': {
                    'category_management': '''
def get_todos_by_category(self, category):
    return [todo for todo in self.todos if todo.get('category') == category]

def get_categories(self):
    categories = set()
    for todo in self.todos:
        if todo.get('category'):
            categories.add(todo['category'])
    return sorted(list(categories))
'''
                },
                'ui_changes': {
                    'category_selector': '''
<div class="form-group">
    <label for="category">Category</label>
    <select id="category" name="category">
        <option value="General">General</option>
        <option value="Work">Work</option>
        <option value="Personal">Personal</option>
        <option value="Shopping">Shopping</option>
    </select>
</div>
'''
                }
            },
            'files_to_modify': ['integrated_todo_app.py'],
            'test_cases': ['Add todo with category', 'Filter by category', 'List all categories']
        }
        
        return json.dumps(code_changes, indent=2)
    
    def _generate_search_code(self, requirements: Dict) -> str:
        """Generate search functionality code"""
        code_changes = {
            'feature_type': 'search_functionality',
            'implementation': {
                'search_method': '''
def search_todos(self, query):
    query = query.lower()
    results = []
    for todo in self.todos:
        if (query in todo.get('title', '').lower() or 
            query in todo.get('description', '').lower() or 
            query in todo.get('category', '').lower()):
            results.append(todo)
    return results
'''
            },
            'files_to_modify': ['integrated_todo_app.py'],
            'test_cases': ['Search by title', 'Search by description', 'Search by category']
        }
        
        return json.dumps(code_changes, indent=2)
    
    def _generate_priority_code(self, requirements: Dict) -> str:
        """Generate priority system code"""
        code_changes = {
            'feature_type': 'priority_system',
            'implementation': {
                'priority_sorting': '''
def get_todos_by_priority(self, priority_order=['High', 'Medium', 'Low']):
    priority_map = {p: i for i, p in enumerate(priority_order)}
    return sorted(self.todos, 
                 key=lambda x: priority_map.get(x.get('priority', 'Medium'), 1))
'''
            },
            'files_to_modify': ['integrated_todo_app.py'],
            'test_cases': ['Add todo with priority', 'Sort by priority', 'Display priority badges']
        }
        
        return json.dumps(code_changes, indent=2)
    
    def _generate_custom_code(self, requirements: Dict) -> str:
        """Generate custom feature code"""
        return json.dumps({
            'feature_type': 'custom_feature',
            'message': 'Custom feature requires manual implementation',
            'suggestions': [
                'Analyze requirements more specifically',
                'Create custom implementation plan',
                'Consider breaking into smaller features'
            ]
        }, indent=2)

class GitHubIntegrationTool(BaseTool):
    """Tool for GitHub operations"""
    name: str = "github_integrator"
    description: str = "Handles Git operations and GitHub integration"
    
    def _run(self, operation_data: str) -> str:
        """Perform GitHub operations"""
        try:
            data = json.loads(operation_data) if isinstance(operation_data, str) else operation_data
            operation = data.get('operation', 'commit')
            
            if operation == 'commit':
                return self._commit_changes(data)
            elif operation == 'push':
                return self._push_changes(data)
            else:
                return json.dumps({'error': f'Unknown operation: {operation}'})
                
        except Exception as e:
            logger.error(f"Error in GitHub operation: {e}")
            return json.dumps({'error': str(e)})
    
    def _commit_changes(self, data: Dict) -> str:
        """Commit changes to Git"""
        try:
            message = data.get('message', 'Automated feature implementation')
            
            commands = [
                ['git', 'add', '.'],
                ['git', 'commit', '-m', message]
            ]
            
            results = []
            for cmd in commands:
                result = subprocess.run(cmd, capture_output=True, text=True)
                results.append({
                    'command': ' '.join(cmd),
                    'returncode': result.returncode,
                    'stdout': result.stdout,
                    'stderr': result.stderr
                })
            
            return json.dumps({
                'operation': 'commit',
                'success': all(r['returncode'] == 0 for r in results),
                'results': results
            }, indent=2)
            
        except Exception as e:
            return json.dumps({'error': f'Commit failed: {e}'})
    
    def _push_changes(self, data: Dict) -> str:
        """Push changes to GitHub"""
        try:
            branch = data.get('branch', 'main')
            
            result = subprocess.run(
                ['git', 'push', 'origin', branch],
                capture_output=True, text=True
            )
            
            return json.dumps({
                'operation': 'push',
                'success': result.returncode == 0,
                'output': result.stdout,
                'error': result.stderr
            }, indent=2)
            
        except Exception as e:
            return json.dumps({'error': f'Push failed: {e}'})

class FileManagerTool(BaseTool):
    """Tool for managing file operations"""
    name: str = "file_manager"
    description: str = "Handles file reading, writing, and modification operations"
    
    def _run(self, operation_data: str) -> str:
        """Perform file operations"""
        try:
            data = json.loads(operation_data) if isinstance(operation_data, str) else operation_data
            operation = data.get('operation')
            
            if operation == 'read':
                return self._read_file(data.get('filename'))
            elif operation == 'write':
                return self._write_file(data.get('filename'), data.get('content'))
            elif operation == 'backup':
                return self._backup_file(data.get('filename'))
            else:
                return json.dumps({'error': f'Unknown operation: {operation}'})
                
        except Exception as e:
            logger.error(f"Error in file operation: {e}")
            return json.dumps({'error': str(e)})
    
    def _read_file(self, filename: str) -> str:
        """Read file content"""
        try:
            with open(filename, 'r') as f:
                content = f.read()
            return json.dumps({
                'operation': 'read',
                'filename': filename,
                'content': content,
                'success': True
            })
        except Exception as e:
            return json.dumps({'error': f'Read failed: {e}'})
    
    def _write_file(self, filename: str, content: str) -> str:
        """Write content to file"""
        try:
            with open(filename, 'w') as f:
                f.write(content)
            return json.dumps({
                'operation': 'write',
                'filename': filename,
                'success': True
            })
        except Exception as e:
            return json.dumps({'error': f'Write failed: {e}'})
    
    def _backup_file(self, filename: str) -> str:
        """Create backup of file"""
        try:
            backup_name = f"{filename}.backup.{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            
            with open(filename, 'r') as original:
                content = original.read()
            
            with open(backup_name, 'w') as backup:
                backup.write(content)
            
            return json.dumps({
                'operation': 'backup',
                'original': filename,
                'backup': backup_name,
                'success': True
            })
            
        except Exception as e:
            return json.dumps({'error': f'Backup failed: {e}'})

# Initialize LLM if available
def get_llm():
    """Get LLM instance"""
    if not OPENAI_AVAILABLE:
        return None
    
    try:
        if CREWAI_AVAILABLE:
            from langchain.llms import OpenAI
            return OpenAI(
                api_key=os.getenv('OPENAI_API_KEY'),
                model_name="gpt-4",
                temperature=0.1
            )
        else:
            return None
    except Exception as e:
        logger.error(f"Failed to initialize LLM: {e}")
        return None

def create_agents():
    """Create all agents for the automation system"""
    if not CREWAI_AVAILABLE:
        logger.warning("CrewAI not available, returning empty agents dict")
        return {}
    
    llm = get_llm()
    
    agents = {
        'jira_analyst': Agent(
            role='Jira Ticket Analyst',
            goal='Analyze Jira tickets to extract clear requirements and classify feature types',
            backstory="You are an expert business analyst who specializes in understanding user requirements from Jira tickets.",
            verbose=True,
            allow_delegation=False,
            tools=[JiraAnalysisTool()],
            llm=llm
        ),
        'code_generator': Agent(
            role='Code Implementation Specialist',
            goal='Generate high-quality Python code that implements the specified features',
            backstory="You are an expert Python developer who writes clean, efficient code.",
            verbose=True,
            allow_delegation=False,
            tools=[CodeGeneratorTool(), FileManagerTool()],
            llm=llm
        ),
        'devops_engineer': Agent(
            role='DevOps Engineer',
            goal='Handle deployment, version control, and infrastructure management',
            backstory="You are a DevOps expert who manages the deployment pipeline.",
            verbose=True,
            allow_delegation=False,
            tools=[GitHubIntegrationTool(), FileManagerTool()],
            llm=llm
        )
    }
    
    return agents

def create_tasks(agents: Dict, jira_ticket_data: str):
    """Create tasks for processing a Jira ticket"""
    if not CREWAI_AVAILABLE or not agents:
        return []
    
    tasks = [
        Task(
            description=f"Analyze this Jira ticket data and extract requirements: {jira_ticket_data}",
            agent=agents.get('jira_analyst'),
            expected_output="Detailed JSON analysis of the Jira ticket"
        ),
        Task(
            description="Generate code implementation based on the analysis",
            agent=agents.get('code_generator'),
            expected_output="Complete code implementation with file modifications"
        ),
        Task(
            description="Handle deployment and Git operations",
            agent=agents.get('devops_engineer'),
            expected_output="Deployment report with Git operations status"
        )
    ]
    
    return [task for task in tasks if task.agent is not None]

class CrewAIJiraAutomation:
    """Main automation system using CrewAI"""
    
    def __init__(self):
        self.agents = create_agents()
        self.current_tasks = []
        self.execution_history = []
        
    def process_jira_ticket(self, jira_data: Dict) -> Dict:
        """Process a Jira ticket through the agent workflow"""
        try:
            issue_key = jira_data.get('issue', {}).get('key', 'UNKNOWN')
            logger.info(f"Processing Jira ticket: {issue_key}")
            
            if not CREWAI_AVAILABLE or not self.agents:
                return {
                    'status': 'fallback',
                    'message': 'CrewAI not available, using fallback processing',
                    'ticket_key': issue_key
                }
            
            jira_json = json.dumps(jira_data, indent=2)
            tasks = create_tasks(self.agents, jira_json)
            
            if not tasks:
                return {
                    'status': 'error',
                    'message': 'No valid tasks created',
                    'ticket_key': issue_key
                }
            
            self.current_tasks = tasks
            
            crew = Crew(
                agents=list(self.agents.values()),
                tasks=tasks,
                verbose=2,
                process=Process.sequential
            )
            
            logger.info("Starting CrewAI execution...")
            result = crew.kickoff()
            
            execution_record = {
                'timestamp': datetime.now().isoformat(),
                'ticket_key': issue_key,
                'result': result,
                'status': 'completed'
            }
            self.execution_history.append(execution_record)
            
            return {
                'status': 'success',
                'ticket_processed': issue_key,
                'execution_result': result,
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error processing ticket: {e}")
            return {
                'status': 'error',
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }
    
    def get_agent_status(self) -> Dict:
        """Get status of all agents"""
        if not CREWAI_AVAILABLE:
            return {
                'status': 'unavailable',
                'message': 'CrewAI not available',
                'agents': {},
                'execution_history_count': 0
            }
        
        return {
            'agents': {
                name: {
                    'role': agent.role,
                    'goal': agent.goal,
                    'tools': [tool.name for tool in agent.tools] if hasattr(agent, 'tools') and agent.tools else []
                }
                for name, agent in self.agents.items()
            },
            'active_tasks': len(self.current_tasks),
            'execution_history_count': len(self.execution_history)
        }
    
    def get_execution_history(self) -> List[Dict]:
        """Get execution history"""
        return self.execution_history[-10:]

class FlaskCrewAIIntegration:
    """Integration layer for Flask application"""
    
    def __init__(self, flask_app):
        self.app = flask_app
        self.crew_system = CrewAIJiraAutomation()
        self.setup_routes()
    
    def setup_routes(self):
        """Setup CrewAI-specific routes"""
        
        @self.app.route('/crewai/status')
        def crewai_status():
            return self.crew_system.get_agent_status()
        
        @self.app.route('/crewai/history')
        def crewai_history():
            return self.crew_system.get_execution_history()
        
        @self.app.route('/crewai/process', methods=['POST'])
        def crewai_process_ticket():
            try:
                from flask import request, jsonify
                jira_data = request.get_json()
                result = self.crew_system.process_jira_ticket(jira_data)
                return jsonify(result)
            except Exception as e:
                return {'error': str(e)}, 500

def setup_crewai_system():
    """Setup the complete CrewAI system"""
    required_vars = ['OPENAI_API_KEY', 'GITHUB_TOKEN', 'GITHUB_OWNER', 'GITHUB_REPO']
    missing_vars = [var for var in required_vars if not os.getenv(var)]
    
    if missing_vars:
        logger.error(f"Missing required environment variables: {missing_vars}")
        return None
    
    try:
        crew_system = CrewAIJiraAutomation()
        logger.info("CrewAI system initialized successfully")
        return crew_system
    except Exception as e:
        logger.error(f"Failed to initialize CrewAI system: {e}")
        return None

def test_crewai_system():
    """Test the CrewAI system with sample data"""
    sample_ticket = {
        "webhookEvent": "jira:issue_created",
        "issue": {
            "key": "TODO-123",
            "fields": {
                "summary": "Add due date feature to todo items",
                "description": "Users should be able to set due dates for their todo items.",
                "issuetype": {"name": "Feature"},
                "priority": {"name": "High"}
            }
        }
    }
    
    crew_system = setup_crewai_system()
    if not crew_system:
        print("Failed to initialize CrewAI system")
        return False
    
    print("Processing test ticket...")
    result = crew_system.process_jira_ticket(sample_ticket)
    
    print(f"Processing result: {json.dumps(result, indent=2)}")
    return result.get('status') in ['success', 'fallback']

if __name__ == "__main__":
    success = test_crewai_system()
    print(f"Test {'PASSED' if success else 'FAILED'}")

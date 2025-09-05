#!/usr/bin/env python3
"""
Enhanced Main Application with CrewAI Integration - Fixed Route Conflicts
"""

import os
import sys
import logging
from flask import Flask, request, jsonify, render_template_string
from datetime import datetime

# Import existing functionality
try:
    from main import *  # Import all existing main.py functionality
    print("✅ Imported existing main.py functionality")
except ImportError as e:
    print(f"⚠️ Could not import main.py: {e}")
    # Create basic Flask app if main.py import fails
    app = Flask(__name__)

# Import CrewAI components
try:
    from crewai_agents import CrewAIJiraAutomation
    from crewai_config import config
    CREWAI_AVAILABLE = True
    print("✅ CrewAI components imported successfully")
except ImportError as e:
    print(f"⚠️ CrewAI not available: {e}")
    print("System will run in fallback mode")
    CREWAI_AVAILABLE = False

def create_enhanced_app():
    """Create Flask app with CrewAI integration"""
    
    # Use existing app from main.py or create new one
    app = globals().get('app', Flask(__name__))
    
    # Initialize CrewAI if available and properly configured
    crew_system = None
    if CREWAI_AVAILABLE:
        config_status = config.validate_config()
        if config_status['valid']:
            try:
                crew_system = CrewAIJiraAutomation()
                print("✅ CrewAI integration initialized successfully")
            except Exception as e:
                print(f"❌ Failed to initialize CrewAI: {e}")
        else:
            print(f"❌ CrewAI configuration invalid: {config_status['issues']}")
    
    # Enhanced Jira webhook with CrewAI processing
    @app.route('/jira-webhook-crewai', methods=['POST'])
    def enhanced_jira_webhook():
        """Enhanced Jira webhook with CrewAI processing"""
        try:
            print("🎫 Enhanced Jira webhook received")
            
            # Get webhook data
            data = request.get_json()
            if not data:
                return jsonify({'error': 'No data provided'}), 400
            
            # Verify signature if configured
            signature = request.headers.get('X-Hub-Signature-256', '')
            webhook_secret = os.getenv('JIRA_WEBHOOK_SECRET', '')
            
            if webhook_secret and hasattr(globals(), 'verify_webhook_signature'):
                if not verify_webhook_signature(request.data, signature, webhook_secret):
                    print("⚠️ Invalid webhook signature")
                    return jsonify({'error': 'Invalid signature'}), 403
            
            issue = data.get('issue', {})
            if issue:
                issue_key = issue.get('key', 'UNKNOWN')
                fields = issue.get('fields', {})
                summary = fields.get('summary', '')
                description = fields.get('description', '')
                
                print(f"📋 Processing ticket {issue_key}: {summary}")
                
                # Update automation stats if available
                if 'automation_stats' in globals():
                    automation_stats['tickets_processed'] += 1
                    automation_stats['last_deployment'] = datetime.now().isoformat()
                
                # Try CrewAI processing first
                crewai_result = None
                if crew_system:
                    try:
                        print(f"🤖 Processing {issue_key} with CrewAI agents...")
                        crewai_result = crew_system.process_jira_ticket(data)
                        
                        if crewai_result.get('status') == 'success':
                            return jsonify({
                                'status': 'processed_with_crewai',
                                'issue_key': issue_key,
                                'summary': summary,
                                'crewai_result': crewai_result,
                                'automation_stats': globals().get('automation_stats', {}),
                                'timestamp': datetime.now().isoformat()
                            }), 200
                    except Exception as e:
                        print(f"❌ CrewAI processing failed: {e}")
                        crewai_result = {'status': 'error', 'error': str(e)}
                
                # Fallback to existing processing
                fallback_result = None
                if 'process_jira_ticket' in globals():
                    try:
                        print(f"🔄 Using fallback processing for {issue_key}")
                        fallback_result = process_jira_ticket(issue_key, summary, description)
                    except Exception as e:
                        print(f"❌ Fallback processing failed: {e}")
                        fallback_result = {'status': 'error', 'error': str(e)}
                
                return jsonify({
                    'status': 'processed_with_fallback',
                    'issue_key': issue_key,
                    'summary': summary,
                    'crewai_attempted': crewai_result is not None,
                    'crewai_result': crewai_result,
                    'fallback_result': fallback_result,
                    'automation_stats': globals().get('automation_stats', {}),
                    'timestamp': datetime.now().isoformat()
                }), 200
            else:
                return jsonify({
                    'status': 'received_no_issue',
                    'message': 'Webhook received but no issue data found',
                    'timestamp': datetime.now().isoformat()
                }), 200
                
        except Exception as e:
            print(f"❌ Enhanced webhook error: {e}")
            return jsonify({
                'status': 'error',
                'message': str(e),
                'timestamp': datetime.now().isoformat()
            }), 500
    
    # CrewAI Status endpoint (unique route name)
    @app.route('/crewai/system-status')
    def crewai_system_status():
        """Get CrewAI system status"""
        if crew_system:
            try:
                return jsonify(crew_system.get_agent_status())
            except Exception as e:
                return jsonify({
                    'status': 'error',
                    'message': str(e),
                    'crewai_available': CREWAI_AVAILABLE
                })
        else:
            return jsonify({
                'status': 'unavailable',
                'message': 'CrewAI not initialized',
                'crewai_available': CREWAI_AVAILABLE,
                'fallback_available': 'process_jira_ticket' in globals()
            })
    
    # CrewAI History endpoint
    @app.route('/crewai/execution-history')
    def crewai_execution_history():
        """Get CrewAI execution history"""
        if crew_system:
            try:
                return jsonify(crew_system.get_execution_history())
            except Exception as e:
                return jsonify({'error': str(e)})
        else:
            return jsonify([])
    
    # CrewAI Test endpoint
    @app.route('/crewai/test-process', methods=['POST'])
    def crewai_test_process():
        """Test CrewAI processing"""
        if crew_system:
            try:
                jira_data = request.get_json()
                result = crew_system.process_jira_ticket(jira_data)
                return jsonify(result)
            except Exception as e:
                return jsonify({'error': str(e)}), 500
        else:
            return jsonify({
                'status': 'unavailable',
                'message': 'CrewAI not initialized'
            }), 503
    
    # CrewAI Dashboard
    @app.route('/crewai/dashboard')
    def crewai_dashboard():
        """CrewAI management dashboard"""
        dashboard_html = '''
<!DOCTYPE html>
<html>
<head>
    <title>CrewAI Automation Dashboard</title>
    <style>
        body { font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; margin: 0; padding: 20px; background: #f5f5f5; }
        .container { max-width: 1200px; margin: 0 auto; }
        .card { background: white; padding: 25px; margin: 20px 0; border-radius: 15px; box-shadow: 0 4px 15px rgba(0,0,0,0.1); }
        .header { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; text-align: center; }
        .status-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 20px; margin: 20px 0; }
        .status-item { background: #f8f9fa; padding: 20px; border-radius: 10px; border-left: 5px solid #667eea; text-align: center; }
        .status-value { font-size: 2em; font-weight: bold; color: #667eea; }
        .btn { background: #667eea; color: white; padding: 12px 24px; border: none; border-radius: 8px; cursor: pointer; text-decoration: none; display: inline-block; margin: 5px; transition: all 0.3s; }
        .btn:hover { background: #5a67d8; transform: translateY(-2px); }
        .btn-success { background: #28a745; }
        .btn-warning { background: #ffc107; color: #333; }
        .btn-danger { background: #dc3545; }
        .agent-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(350px, 1fr)); gap: 20px; }
        .agent-card { background: #fff; border: 1px solid #e9ecef; padding: 20px; border-radius: 10px; border-left: 4px solid #667eea; }
        .log-entry { background: #f8f9fa; margin: 10px 0; padding: 15px; border-radius: 8px; border-left: 3px solid #28a745; }
        .error { border-left-color: #dc3545; }
        .warning { border-left-color: #ffc107; }
    </style>
</head>
<body>
    <div class="container">
        <div class="card header">
            <h1>🤖 CrewAI Multi-Agent Dashboard</h1>
            <p>AI-Powered Jira to Code Automation System</p>
        </div>
        
        <div class="card">
            <h2>🚀 System Status</h2>
            <div class="status-grid">
                <div class="status-item">
                    <div class="status-value" id="crewai-status">Loading...</div>
                    <div>CrewAI Status</div>
                </div>
                <div class="status-item">
                    <div class="status-value" id="agent-count">Loading...</div>
                    <div>Active Agents</div>
                </div>
                <div class="status-item">
                    <div class="status-value" id="execution-count">Loading...</div>
                    <div>Total Executions</div>
                </div>
                <div class="status-item">
                    <div class="status-value" id="config-status">Loading...</div>
                    <div>Configuration</div>
                </div>
            </div>
        </div>
        
        <div class="card">
            <h2>⚡ Quick Actions</h2>
            <a href="/crewai/system-status" class="btn">📊 Status API</a>
            <a href="/crewai/execution-history" class="btn">📋 Execution History</a>
            <button onclick="testCrewAI()" class="btn btn-success">🧪 Test CrewAI System</button>
            <a href="/health" class="btn btn-warning">🏥 Health Check</a>
            <a href="/" class="btn">📝 Todo App</a>
            <a href="/automation/status" class="btn">🔧 Legacy Automation</a>
        </div>
        
        <div class="card">
            <h2>🤖 AI Agents</h2>
            <div class="agent-grid" id="agent-grid">
                <div class="agent-card">Loading agents...</div>
            </div>
        </div>
        
        <div class="card">
            <h2>📋 Recent Activity</h2>
            <div id="recent-activity">
                <div class="log-entry">System initializing...</div>
            </div>
        </div>
        
        <div class="card">
            <h2>🔧 Configuration Details</h2>
            <div id="config-details">Loading configuration...</div>
        </div>
    </div>
    
    <script>
        async function loadDashboardData() {
            try {
                const response = await fetch('/crewai/system-status');
                const data = await response.json();
                
                if (data.status === 'unavailable') {
                    document.getElementById('crewai-status').textContent = '❌ Offline';
                    document.getElementById('agent-count').textContent = '0';
                    document.getElementById('execution-count').textContent = '0';
                    document.getElementById('config-status').textContent = '❌ Invalid';
                    
                    document.getElementById('agent-grid').innerHTML = 
                        '<div class="agent-card">CrewAI not available. Check configuration and dependencies.</div>';
                    
                    document.getElementById('config-details').innerHTML = 
                        '<div style="color: #dc3545;">CrewAI system not initialized. Check environment variables and dependencies.</div>';
                } else {
                    document.getElementById('crewai-status').textContent = '✅ Active';
                    document.getElementById('agent-count').textContent = Object.keys(data.agents || {}).length;
                    document.getElementById('execution-count').textContent = data.execution_history_count || 0;
                    document.getElementById('config-status').textContent = '✅ Valid';
                    
                    // Load agents
                    const agentGrid = document.getElementById('agent-grid');
                    if (data.agents && Object.keys(data.agents).length > 0) {
                        agentGrid.innerHTML = Object.entries(data.agents).map(([name, agent]) => `
                            <div class="agent-card">
                                <h4>🤖 ${name.replace('_', ' ').toUpperCase()}</h4>
                                <p><strong>Role:</strong> ${agent.role}</p>
                                <p><strong>Tools:</strong> ${agent.tools?.join(', ') || 'None'}</p>
                                <p><strong>Goal:</strong> ${agent.goal?.substring(0, 100)}...</p>
                            </div>
                        `).join('');
                    } else {
                        agentGrid.innerHTML = '<div class="agent-card">No agents loaded</div>';
                    }
                }
                
                // Load execution history
                try {
                    const historyResponse = await fetch('/crewai/execution-history');
                    const historyData = await historyResponse.json();
                    
                    const activityDiv = document.getElementById('recent-activity');
                    if (Array.isArray(historyData) && historyData.length > 0) {
                        activityDiv.innerHTML = historyData.slice(-5).map(exec => `
                            <div class="log-entry">
                                <strong>🎫 ${exec.ticket_key}</strong> - ${exec.status}<br>
                                <small>⏰ ${new Date(exec.timestamp).toLocaleString()}</small>
                            </div>
                        `).join('');
                    } else {
                        activityDiv.innerHTML = '<div class="log-entry">No recent executions</div>';
                    }
                } catch (e) {
                    document.getElementById('recent-activity').innerHTML = 
                        '<div class="log-entry error">Could not load execution history</div>';
                }
                
            } catch (error) {
                console.error('Error loading dashboard data:', error);
                document.getElementById('crewai-status').textContent = '❌ Error';
                document.getElementById('agent-count').textContent = '?';
                document.getElementById('execution-count').textContent = '?';
                document.getElementById('config-status').textContent = '❌ Error';
            }
        }
        
        async function testCrewAI() {
            const testData = {
                "webhookEvent": "jira:issue_created",
                "issue": {
                    "key": "TEST-" + Date.now(),
                    "fields": {
                        "summary": "Test CrewAI automation system",
                        "description": "This is a test ticket to verify the CrewAI multi-agent system is working correctly. It should trigger all agents in sequence.",
                        "issuetype": {"name": "Test"},
                        "priority": {"name": "Medium"}
                    }
                }
            };
            
            try {
                document.getElementById('recent-activity').innerHTML = 
                    '<div class="log-entry warning">🧪 Running CrewAI test...</div>' + 
                    document.getElementById('recent-activity').innerHTML;
                
                const response = await fetch('/crewai/test-process', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify(testData)
                });
                
                const result = await response.json();
                
                if (result.status === 'success') {
                    alert('✅ CrewAI test successful! Check the Recent Activity section for details.');
                } else {
                    alert(`⚠️ CrewAI test completed with status: ${result.status}\\n\\nCheck console for details.`);
                }
                
                console.log('CrewAI Test Result:', result);
                
                // Refresh dashboard after test
                setTimeout(() => loadDashboardData(), 2000);
                
            } catch (error) {
                alert(`❌ CrewAI test failed: ${error.message}`);
                console.error('Test error:', error);
            }
        }
        
        // Load data on page load
        loadDashboardData();
        
        // Auto-refresh every 30 seconds
        setInterval(loadDashboardData, 30000);
        
        // Add some visual feedback
        document.addEventListener('DOMContentLoaded', function() {
            console.log('🚀 CrewAI Dashboard loaded');
        });
    </script>
</body>
</html>
        '''
        return dashboard_html
    
    return app

def main():
    """Enhanced main function with CrewAI support"""
    print("🚀 ENHANCED TODO APP WITH CREWAI MULTI-AGENT SYSTEM")
    print("=" * 60)
    print("🎯 Features:")
    print("  • Original Todo App functionality")
    print("  • AI agents for automated feature implementation")
    print("  • Enhanced Jira webhook processing")
    print("  • Automatic fallback to legacy system")
    print("=" * 60)
    
    # Initialize existing application if available
    if 'initialize_application' in globals():
        if not initialize_application():
            print("❌ Application initialization failed")
            return False
    
    # Create enhanced app
    app = create_enhanced_app()
    
    # Configuration status
    if CREWAI_AVAILABLE:
        config_status = config.validate_config()
        if config_status['valid']:
            print("✅ CrewAI configuration valid - Full AI automation available")
        else:
            print(f"⚠️ CrewAI configuration issues: {config_status['issues']}")
            print("🔄 System will run with fallback processing")
    else:
        print("⚠️ CrewAI not available - Running in legacy mode")
    
    # Start server
    port = int(os.environ.get('PORT', 5000))
    print(f"\n🌟 Starting enhanced server on port {port}")
    print("🔗 Available endpoints:")
    print("  📝 Todo App: /")
    print("  🎫 Original Jira Webhook: /jira-webhook")
    print("  🤖 Enhanced Jira Webhook: /jira-webhook-crewai")
    print("  📊 CrewAI Dashboard: /crewai/dashboard")
    print("  📈 CrewAI Status: /crewai/system-status")
    print("  🏥 Health Check: /health")
    print("  ⚙️ Automation Status: /automation/status")
    
    try:
        app.run(
            host='0.0.0.0',
            port=port,
            debug=False,
            threaded=True
        )
        return True
    except Exception as e:
        print(f"❌ Server failed to start: {e}")
        return False

if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)

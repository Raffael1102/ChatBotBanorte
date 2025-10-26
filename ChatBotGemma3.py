import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import json
import requests
import threading
from datetime import datetime
import subprocess
import sys
from enum import Enum
from typing import Dict, List, Any, Optional

# Definiciones MCP
class MCPMessageType(Enum):
    TOOL_REQUEST = "tool_request"
    DATA_QUERY = "data_query"
    CONTEXT_UPDATE = "context_update"

class MCPTool:
    def __init__(self, name: str, description: str, parameters: Dict):
        self.name = name
        self.description = description
        self.parameters = parameters

class MCPClient:
    def __init__(self, financial_data: List[Dict]):
        self.financial_data = financial_data
        self.available_tools = self._initialize_tools()
        self.context = {}
    
    def _initialize_tools(self) -> Dict[str, MCPTool]:
        return {
            "get_financial_summary": MCPTool(
                name="get_financial_summary",
                description="Obtiene un resumen financiero completo",
                parameters={"user_id": "int (opcional)"}
            ),
            "analyze_expenses": MCPTool(
                name="analyze_expenses",
                description="Analiza gastos por categoría y período",
                parameters={"category": "str (opcional)", "time_period": "str (opcional)"}
            ),
            "compare_income_expenses": MCPTool(
                name="compare_income_expenses",
                description="Compara ingresos vs gastos",
                parameters={"user_id": "int (opcional)"}
            ),
            "get_transaction_history": MCPTool(
                name="get_transaction_history",
                description="Obtiene historial de transacciones",
                parameters={"limit": "int", "user_id": "int (opcional)"}
            ),
            "categorical_analysis": MCPTool(
                name="categorical_analysis",
                description="Análisis detallado por categorías",
                parameters={"user_id": "int (opcional)"}
            ),
            "trend_analysis": MCPTool(
                name="trend_analysis",
                description="Analiza tendencias en los datos financieros",
                parameters={"user_id": "int (opcional)", "period": "str"}
            )
        }
    
    def process_message(self, message: str, user_id: Optional[int] = None) -> Dict[str, Any]:
        """Procesa mensajes usando el protocolo MCP"""
        self._update_context(user_id)
        
        # Análisis simple de intención
        message_lower = message.lower()
        
        if any(word in message_lower for word in ['resumen', 'summary', 'total', 'balance', 'general']):
            return self._execute_tool("get_financial_summary", {"user_id": user_id})
        
        elif any(word in message_lower for word in ['gasto', 'expense', 'categoría', 'category', 'gastos']):
            return self._execute_tool("analyze_expenses", {"user_id": user_id})
        
        elif any(word in message_lower for word in ['comparar', 'compare', 'ingreso', 'income', 'vs']):
            return self._execute_tool("compare_income_expenses", {"user_id": user_id})
        
        elif any(word in message_lower for word in ['historial', 'history', 'transaccion', 'transaction', 'reciente']):
            return self._execute_tool("get_transaction_history", {"user_id": user_id, "limit": 10})
        
        elif any(word in message_lower for word in ['tendencia', 'trend', 'evolución', 'análisis']):
            return self._execute_tool("trend_analysis", {"user_id": user_id, "period": "monthly"})
        
        else:
            return self._execute_tool("categorical_analysis", {"user_id": user_id})
    
    def _update_context(self, user_id: Optional[int] = None):
        """Actualiza el contexto MCP con datos relevantes"""
        user_data = self._get_user_data(user_id)
        
        self.context = {
            "user_id": user_id,
            "total_transactions": len(user_data),
            "available_categories": list(set(item['categoria'] for item in user_data)),
            "date_range": self._get_date_range(user_data),
            "data_quality": self._assess_data_quality(user_data),
            "last_update": datetime.now().isoformat()
        }
    
    def _get_user_data(self, user_id: Optional[int] = None) -> List[Dict]:
        """Obtiene datos del usuario específico o todos los datos"""
        if user_id is None:
            return self.financial_data
        return [item for item in self.financial_data if item['id_usuario'] == user_id]
    
    def _get_date_range(self, data: List[Dict]) -> Dict:
        """Calcula el rango de fechas de los datos"""
        if not data:
            return {"start": None, "end": None}
        
        try:
            dates = [datetime.strptime(item['fecha'], '%m/%d/%Y') for item in data]
            return {
                "start": min(dates).strftime('%Y-%m-%d'),
                "end": max(dates).strftime('%Y-%m-%d')
            }
        except:
            return {"start": "Unknown", "end": "Unknown"}
    
    def _assess_data_quality(self, data: List[Dict]) -> Dict:
        """Evalúa la calidad de los datos"""
        total = len(data)
        if total == 0:
            return {"completeness": "empty", "balance": "none"}
        
        income_count = len([item for item in data if item['tipo'] == 'ingreso'])
        expense_count = len([item for item in data if item['tipo'] == 'gasto'])
        
        return {
            "total_entries": total,
            "income_entries": income_count,
            "expense_entries": expense_count,
            "completeness": "high" if total > 10 else "medium" if total > 0 else "low",
            "balance": "good" if income_count > 0 and expense_count > 0 else "partial"
        }
    
    def _execute_tool(self, tool_name: str, parameters: Dict) -> Dict[str, Any]:
        """Ejecuta una herramienta MCP específica"""
        if tool_name not in self.available_tools:
            return {"error": f"Herramienta {tool_name} no disponible"}
        
        user_data = self._get_user_data(parameters.get('user_id'))
        
        if tool_name == "get_financial_summary":
            return self._get_financial_summary(user_data)
        
        elif tool_name == "analyze_expenses":
            return self._analyze_expenses(user_data, parameters.get('category'))
        
        elif tool_name == "compare_income_expenses":
            return self._compare_income_expenses(user_data)
        
        elif tool_name == "get_transaction_history":
            return self._get_transaction_history(user_data, parameters.get('limit', 10))
        
        elif tool_name == "categorical_analysis":
            return self._categorical_analysis(user_data)
        
        elif tool_name == "trend_analysis":
            return self._trend_analysis(user_data, parameters.get('period', 'monthly'))
        
        return {"error": "Herramienta no implementada"}
    
    def _get_financial_summary(self, data: List[Dict]) -> Dict[str, Any]:
        """Genera resumen financiero"""
        total_income = sum(item['monto'] for item in data if item['tipo'] == 'ingreso')
        total_expenses = sum(item['monto'] for item in data if item['tipo'] == 'gasto')
        net_balance = total_income - total_expenses
        
        return {
            "tool_used": "get_financial_summary",
            "result": {
                "total_income": total_income,
                "total_expenses": total_expenses,
                "net_balance": net_balance,
                "transaction_count": len(data),
                "period": self._get_date_range(data),
                "average_transaction": (total_income + total_expenses) / len(data) if data else 0
            },
            "context_updates": {
                "current_balance": net_balance,
                "last_analysis": datetime.now().isoformat()
            }
        }
    
    def _analyze_expenses(self, data: List[Dict], category: Optional[str] = None) -> Dict[str, Any]:
        """Analiza gastos por categoría"""
        expenses = [item for item in data if item['tipo'] == 'gasto']
        
        if category:
            expenses = [item for item in expenses if item['categoria'].lower() == category.lower()]
        
        categories = {}
        for expense in expenses:
            cat = expense['categoria']
            if cat in categories:
                categories[cat] += expense['monto']
            else:
                categories[cat] = expense['monto']
        
        # Calcular porcentajes
        total_expenses = sum(categories.values())
        categories_with_percent = {}
        for cat, amount in categories.items():
            percentage = (amount / total_expenses * 100) if total_expenses > 0 else 0
            categories_with_percent[cat] = {
                "amount": amount,
                "percentage": percentage
            }
        
        return {
            "tool_used": "analyze_expenses",
            "result": {
                "expenses_by_category": categories_with_percent,
                "total_expenses": total_expenses,
                "category_filter": category,
                "expense_count": len(expenses)
            }
        }
    
    def _compare_income_expenses(self, data: List[Dict]) -> Dict[str, Any]:
        """Compara ingresos vs gastos"""
        income_data = [item for item in data if item['tipo'] == 'ingreso']
        expense_data = [item for item in data if item['tipo'] == 'gasto']
        
        total_income = sum(item['monto'] for item in income_data)
        total_expenses = sum(item['monto'] for item in expense_data)
        ratio = total_income / total_expenses if total_expenses > 0 else float('inf')
        
        return {
            "tool_used": "compare_income_expenses",
            "result": {
                "total_income": total_income,
                "total_expenses": total_expenses,
                "difference": total_income - total_expenses,
                "income_count": len(income_data),
                "expense_count": len(expense_data),
                "ratio": ratio,
                "is_positive": total_income > total_expenses
            }
        }
    
    def _get_transaction_history(self, data: List[Dict], limit: int) -> Dict[str, Any]:
        """Obtiene historial de transacciones"""
        try:
            sorted_data = sorted(data, 
                               key=lambda x: datetime.strptime(x['fecha'], '%m/%d/%Y'), 
                               reverse=True)
        except:
            sorted_data = data
        
        recent = sorted_data[:limit]
        
        transactions = []
        for transaction in recent:
            transactions.append({
                "date": transaction['fecha'],
                "description": transaction['descripcion'],
                "amount": transaction['monto'],
                "category": transaction['categoria'],
                "type": transaction['tipo']
            })
        
        return {
            "tool_used": "get_transaction_history",
            "result": {
                "transactions": transactions,
                "count": len(transactions),
                "limit": limit,
                "period": self._get_date_range(recent) if recent else {"start": None, "end": None}
            }
        }
    
    def _categorical_analysis(self, data: List[Dict]) -> Dict[str, Any]:
        """Análisis completo por categorías"""
        categories = {}
        for item in data:
            cat = item['categoria']
            if cat not in categories:
                categories[cat] = {"income": 0, "expenses": 0, "count": 0}
            
            if item['tipo'] == 'ingreso':
                categories[cat]["income"] += item['monto']
            else:
                categories[cat]["expenses"] += item['monto']
            
            categories[cat]["count"] += 1
        
        return {
            "tool_used": "categorical_analysis",
            "result": {
                "categories": categories,
                "insights": self._generate_insights(categories),
                "total_categories": len(categories)
            }
        }
    
    def _trend_analysis(self, data: List[Dict], period: str) -> Dict[str, Any]:
        """Análisis de tendencias"""
        if not data:
            return {
                "tool_used": "trend_analysis",
                "result": {"error": "No hay datos para analizar"}
            }
        
        # Agrupar por mes
        monthly_data = {}
        for item in data:
            try:
                date = datetime.strptime(item['fecha'], '%m/%d/%Y')
                month_key = date.strftime('%Y-%m')
                
                if month_key not in monthly_data:
                    monthly_data[month_key] = {"income": 0, "expenses": 0, "count": 0}
                
                if item['tipo'] == 'ingreso':
                    monthly_data[month_key]["income"] += item['monto']
                else:
                    monthly_data[month_key]["expenses"] += item['monto']
                
                monthly_data[month_key]["count"] += 1
            except:
                continue
        
        return {
            "tool_used": "trend_analysis",
            "result": {
                "monthly_data": monthly_data,
                "period": period,
                "trend_insights": self._generate_trend_insights(monthly_data)
            }
        }
    
    def _generate_insights(self, categories: Dict) -> List[str]:
        """Genera insights automáticos basados en los datos"""
        insights = []
        
        total_income = sum(cat_data["income"] for cat_data in categories.values())
        total_expenses = sum(cat_data["expenses"] for cat_data in categories.values())
        
        if total_income > total_expenses:
            insights.append("✅ Tienes un balance positivo: los ingresos superan los gastos")
        else:
            insights.append("⚠️ Atención: los gastos superan los ingresos")
        
        # Encontrar categoría con mayor gasto
        if categories:
            max_expense_cat = max(categories.items(), 
                                key=lambda x: x[1]["expenses"])
            if max_expense_cat[1]["expenses"] > 0:
                insights.append(f"💰 Mayor gasto en: {max_expense_cat[0]} (${max_expense_cat[1]['expenses']:,.2f})")
            
            # Categorías sin gastos
            no_expense_cats = [cat for cat, data in categories.items() if data["expenses"] == 0 and data["income"] > 0]
            if no_expense_cats:
                insights.append(f"📈 Categorías solo con ingresos: {', '.join(no_expense_cats)}")
        
        return insights
    
    def _generate_trend_insights(self, monthly_data: Dict) -> List[str]:
        """Genera insights de tendencias"""
        insights = []
        
        if len(monthly_data) < 2:
            return ["📊 No hay suficientes datos para análisis de tendencias"]
        
        months = sorted(monthly_data.keys())
        recent_month = months[-1]
        previous_month = months[-2] if len(months) > 1 else None
        
        if previous_month:
            recent_income = monthly_data[recent_month]["income"]
            previous_income = monthly_data[previous_month]["income"]
            income_change = ((recent_income - previous_income) / previous_income * 100) if previous_income > 0 else 0
            
            recent_expenses = monthly_data[recent_month]["expenses"]
            previous_expenses = monthly_data[previous_month]["expenses"]
            expense_change = ((recent_expenses - previous_expenses) / previous_expenses * 100) if previous_expenses > 0 else 0
            
            insights.append(f"📈 Ingresos: {income_change:+.1f}% vs mes anterior")
            insights.append(f"📉 Gastos: {expense_change:+.1f}% vs mes anterior")
            
            if income_change > expense_change:
                insights.append("✅ Tendencia positiva: ingresos creciendo más que gastos")
            else:
                insights.append("⚠️ Tendencia a observar: gastos creciendo más que ingresos")
        
        return insights

# Clase principal del Chatbot actualizada con MCP y Gemma3:4b
class ChatBotApp:
    def __init__(self, root):
        self.root = root
        self.root.title("ChatBot con IA Gemma3:4b y MCP - Sistema Financiero")
        self.root.geometry("1000x800")
        self.root.configure(bg='#f0f0f0')
        
        # Cargar datos
        try:
            with open('Base1.json', 'r', encoding='utf-8') as file:
                self.data = json.load(file)
        except FileNotFoundError:
            messagebox.showerror("Error", "No se encontró el archivo Base1.json")
            self.data = []
        
        # Inicializar cliente MCP
        self.mcp_client = MCPClient(self.data)
        
        # Variables
        self.current_user = None
        self.user_data = []
        self.chat_history = []
        self.ollama_url = "http://127.0.0.1:11434/api/generate"
        self.ollama_available = self.check_ollama_connection()
        
        # Configurar estilo
        self.setup_styles()
        self.create_login_interface()
    
    def setup_styles(self):
        """Configurar estilos para la interfaz"""
        style = ttk.Style()
        style.configure('TFrame', background='#f0f0f0')
        style.configure('TLabel', background='#f0f0f0', font=('Arial', 10))
        style.configure('Title.TLabel', background='#f0f0f0', font=('Arial', 16, 'bold'))
        style.configure('Status.TLabel', font=('Arial', 9))
        style.configure('Tool.TButton', font=('Arial', 9))
    
    def check_ollama_connection(self):
        """Verificar si Ollama está disponible"""
        try:
            response = requests.get("http://127.0.0.1:11434/", timeout=10)
            return response.status_code == 200
        except:
            return False
    
    def create_login_interface(self):
        self.clear_window()
        
        main_frame = ttk.Frame(self.root, padding="30")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Header con título
        header_frame = ttk.Frame(main_frame)
        header_frame.pack(fill=tk.X, pady=(0, 20))
        
        title_label = ttk.Label(header_frame, text="🤖 ChatBot Financiero Inteligente", 
                               style='Title.TLabel')
        title_label.pack(pady=10)
        
        subtitle_label = ttk.Label(header_frame, text="Sistema con MCP y Gemma3:4b", 
                                  font=('Arial', 12))
        subtitle_label.pack()
        
        # Panel de estado
        status_frame = ttk.LabelFrame(main_frame, text="Estado del Sistema", padding="15")
        status_frame.pack(fill=tk.X, pady=10)
        
        status_grid = ttk.Frame(status_frame)
        status_grid.pack(fill=tk.X)
        
        # Estado Ollama
        ollama_status = "✅ Conectado" if self.ollama_available else "❌ No disponible"
        ollama_color = "green" if self.ollama_available else "red"
        ttk.Label(status_grid, text="Ollama:", font=('Arial', 10, 'bold')).grid(row=0, column=0, sticky=tk.W, padx=(0, 10))
        ttk.Label(status_grid, text=ollama_status, foreground=ollama_color).grid(row=0, column=1, sticky=tk.W)
        
        # Estado MCP
        ttk.Label(status_grid, text="MCP:", font=('Arial', 10, 'bold')).grid(row=0, column=2, sticky=tk.W, padx=(20, 10))
        ttk.Label(status_grid, text="✅ Activo", foreground="green").grid(row=0, column=3, sticky=tk.W)
        
        # Estado Modelo
        ttk.Label(status_grid, text="Modelo:", font=('Arial', 10, 'bold')).grid(row=0, column=4, sticky=tk.W, padx=(20, 10))
        ttk.Label(status_grid, text="🤖 gemma3:4b", foreground="blue").grid(row=0, column=5, sticky=tk.W)
        
        # Botones de control
        control_frame = ttk.Frame(status_frame)
        control_frame.pack(fill=tk.X, pady=(10, 0))
        
        ttk.Button(control_frame, text="🔄 Verificar Ollama", 
                  command=self.verify_ollama).pack(side=tk.LEFT, padx=(0, 10))
        
        ttk.Button(control_frame, text="🔧 Modo Local", 
                  command=self.use_local_mode).pack(side=tk.LEFT)
        
        # Interfaz de login
        login_frame = ttk.LabelFrame(main_frame, text="🔐 Iniciar Sesión", padding="20")
        login_frame.pack(fill=tk.BOTH, expand=True, pady=20)
        
        # Formulario de login
        form_frame = ttk.Frame(login_frame)
        form_frame.pack(pady=20)
        
        ttk.Label(form_frame, text="ID de Usuario:", font=('Arial', 11)).grid(row=0, column=0, sticky=tk.W, pady=10)
        self.user_id_var = tk.StringVar()
        user_id_entry = ttk.Entry(form_frame, textvariable=self.user_id_var, width=25, font=('Arial', 11))
        user_id_entry.grid(row=0, column=1, sticky=tk.W, pady=10, padx=(10, 0))
        user_id_entry.focus()
        
        login_button = ttk.Button(form_frame, text="🚀 Iniciar Sesión", 
                                 command=self.authenticate_user, style='Tool.TButton')
        login_button.grid(row=1, column=0, columnspan=2, pady=20)
        
        # Información de usuarios
        user_ids = list(set([item['id_usuario'] for item in self.data]))
        user_ids.sort()
        sample_users = user_ids[:8]
        users_text = ", ".join(map(str, sample_users))
        
        info_frame = ttk.LabelFrame(main_frame, text="👥 Usuarios Disponibles", padding="15")
        info_frame.pack(fill=tk.X, pady=10)
        
        info_label = ttk.Label(info_frame, text=f"IDs de ejemplo: {users_text}", 
                              font=('Arial', 10))
        info_label.pack(pady=5)
        
        if len(user_ids) > 8:
            more_label = ttk.Label(info_frame, text=f"... y {len(user_ids) - 8} usuarios más", 
                                  font=('Arial', 9), foreground='gray')
            more_label.pack()
    
    def verify_ollama(self):
        """Verificar y actualizar el estado de Ollama"""
        self.ollama_available = self.check_ollama_connection()
        
        if self.ollama_available:
            # Probar el modelo específico
            try:
                test_payload = {
                    "model": "gemma3:4b",
                    "prompt": "Responde OK",
                    "stream": False
                }
                response = requests.post(self.ollama_url, json=test_payload, timeout=20)
                if response.status_code == 200:
                    messagebox.showinfo("Estado del Sistema", 
                                       "✅ Ollama conectado\n✅ Modelo gemma3:4b funcionando")
                else:
                    messagebox.showwarning("Estado del Sistema", 
                                          "⚠️ Ollama conectado pero el modelo no responde")
            except:
                messagebox.showerror("Estado del Sistema", 
                                   "❌ Error al comunicarse con el modelo")
        else:
            messagebox.showerror("Estado del Sistema", 
                               "❌ Ollama no está disponible")
        
        self.create_login_interface()
    
    def use_local_mode(self):
        """Usar el chatbot sin Ollama"""
        self.ollama_available = False
        messagebox.showinfo("Modo Local", 
                          "🔧 Modo local activado\nUsando análisis MCP sin IA")
        self.create_chat_interface()
    
    def authenticate_user(self):
        user_id = self.user_id_var.get().strip()
        
        if not user_id:
            messagebox.showwarning("Advertencia", "Por favor, ingresa un ID de usuario")
            return
        
        try:
            user_id = int(user_id)
        except ValueError:
            messagebox.showerror("Error", "El ID de usuario debe ser un número")
            return
        
        # Buscar datos del usuario
        self.user_data = [item for item in self.data if item['id_usuario'] == user_id]
        
        if not self.user_data:
            messagebox.showerror("Error", f"No se encontraron datos para el usuario con ID {user_id}")
            return
        
        self.current_user = user_id
        self.create_chat_interface()
    
    def create_chat_interface(self):
        self.clear_window()
        
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Header con información del usuario
        header_frame = ttk.Frame(main_frame)
        header_frame.pack(fill=tk.X, pady=5)
        
        user_info = f"👤 Usuario: {self.current_user} | 📊 Transacciones: {len(self.user_data)} | 🛠️ Herramientas MCP: {len(self.mcp_client.available_tools)}"
        user_label = ttk.Label(header_frame, text=user_info, font=('Arial', 10, 'bold'))
        user_label.pack(side=tk.LEFT)
        
        # Botones de header
        header_buttons = ttk.Frame(header_frame)
        header_buttons.pack(side=tk.RIGHT)
        
        ttk.Button(header_buttons, text="🔄 Estado", 
                  command=self.show_system_status).pack(side=tk.LEFT, padx=2)
        ttk.Button(header_buttons, text="🚪 Salir", 
                  command=self.create_login_interface).pack(side=tk.LEFT, padx=2)
        
        # Área de chat
        chat_frame = ttk.LabelFrame(main_frame, text="💬 Chat con Gemma3:4b y MCP", padding="15")
        chat_frame.pack(fill=tk.BOTH, expand=True, pady=10)
        
        self.chat_display = scrolledtext.ScrolledText(
            chat_frame, 
            wrap=tk.WORD, 
            width=85, 
            height=20,
            font=('Arial', 10),
            bg='#ffffff',
            fg='#333333'
        )
        self.chat_display.pack(fill=tk.BOTH, expand=True, pady=5)
        
        # Marco de entrada de mensaje
        input_frame = ttk.Frame(chat_frame)
        input_frame.pack(fill=tk.X, pady=10)
        
        self.message_var = tk.StringVar()
        message_entry = ttk.Entry(
            input_frame, 
            textvariable=self.message_var, 
            width=70,
            font=('Arial', 11)
        )
        message_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))
        message_entry.bind("<Return>", lambda e: self.send_message())
        message_entry.focus()
        
        send_button = ttk.Button(input_frame, text="📤 Enviar", 
                                command=self.send_message, style='Tool.TButton')
        send_button.pack(side=tk.RIGHT)
        
        # Panel de herramientas MCP
        tools_frame = ttk.LabelFrame(main_frame, text="🛠️ Herramientas MCP Rápidas", padding="12")
        tools_frame.pack(fill=tk.X, pady=10)
        
        # Primera fila de herramientas
        tools_row1 = ttk.Frame(tools_frame)
        tools_row1.pack(fill=tk.X, pady=5)
        
        tools1 = [
            ("📊 Resumen General", self.mcp_financial_summary),
            ("💰 Análisis Gastos", self.mcp_expense_analysis),
            ("⚖️ Comparar", self.mcp_income_comparison)
        ]
        
        for i, (text, command) in enumerate(tools1):
            ttk.Button(tools_row1, text=text, command=command, style='Tool.TButton').pack(
                side=tk.LEFT, padx=3, expand=True, fill=tk.X)
        
        # Segunda fila de herramientas
        tools_row2 = ttk.Frame(tools_frame)
        tools_row2.pack(fill=tk.X, pady=5)
        
        tools2 = [
            ("📋 Historial", self.mcp_transaction_history),
            ("🔍 Análisis Categórico", self.mcp_categorical_analysis),
            ("📈 Tendencias", self.mcp_trend_analysis)
        ]
        
        for i, (text, command) in enumerate(tools2):
            ttk.Button(tools_row2, text=text, command=command, style='Tool.TButton').pack(
                side=tk.LEFT, padx=3, expand=True, fill=tk.X)
        
        # Mensaje de bienvenida
        welcome_msg = f"""
🤖 ¡Bienvenido usuario {self.current_user}!

Sistema MCP activo con {len(self.mcp_client.available_tools)} herramientas.
Modelo de IA: gemma3:4b
Estado: {'✅ Conectado' if self.ollama_available else '🔧 Modo local'}

Puedes:
• Escribir preguntas en lenguaje natural
• Usar las herramientas MCP para análisis específicos
• Consultar tu historial financiero

¿En qué puedo ayudarte hoy?
        """.strip()
        
        self.display_message("Sistema", welcome_msg)
    
    def show_system_status(self):
        """Mostrar estado actual del sistema"""
        status_msg = f"""
🔧 ESTADO DEL SISTEMA

• Ollama: {'✅ Conectado' if self.ollama_available else '❌ No disponible'}
• Modelo: 🤖 gemma3:4b
• MCP: ✅ Activo ({len(self.mcp_client.available_tools)} herramientas)
• Usuario: {self.current_user}
• Transacciones: {len(self.user_data)}
• Contexto MCP: {len(self.mcp_client.context)} elementos
        """.strip()
        
        self.display_message("Sistema", status_msg)
    
    def send_message(self):
        message = self.message_var.get().strip()
        if not message:
            return
            
        self.message_var.set("")
        self.display_message("Tú", message)
        
        # Procesar con MCP y Gemma3:4b
        threading.Thread(target=self.process_with_mcp, args=(message,), daemon=True).start()
    
    def process_with_mcp(self, message):
        """Procesar mensaje usando el protocolo MCP y Gemma3:4b"""
        self.root.after(0, self.show_typing_indicator)
        
        try:
            # Primero, usar MCP para analizar el mensaje
            mcp_result = self.mcp_client.process_message(message, self.current_user)
            
            # Luego, enviar a Gemma3:4b con el contexto de MCP
            if self.ollama_available:
                response = self.query_gemma_with_mcp(message, mcp_result)
            else:
                response = self.format_mcp_response(mcp_result)
            
            self.root.after(0, lambda: self.hide_typing_indicator(response))
            
        except Exception as e:
            error_msg = f"Error en el procesamiento: {str(e)}"
            self.root.after(0, lambda: self.hide_typing_indicator(error_msg))
    
    def query_gemma_with_mcp(self, message: str, mcp_result: Dict) -> str:
        """Consultar Gemma3:4b con contexto MCP"""
        prompt = self.build_mcp_prompt(message, mcp_result)
        
        payload = {
            "model": "gemma3:4b",
            "prompt": prompt,
            "stream": False
        }
        
        try:
            response = requests.post(self.ollama_url, json=payload, timeout=50)
            
            if response.status_code == 404:
                # Intentar con API de chat
                return self.try_chat_api(prompt)
            
            response.raise_for_status()
            result = response.json()
            return result.get("response", "No se pudo obtener una respuesta del modelo.")
            
        except requests.exceptions.ConnectionError:
            self.ollama_available = False
            return "❌ Error de conexión con Ollama. Cambiando a modo local."
        except requests.exceptions.Timeout:
            return "⏰ Timeout al conectar con el modelo. Intentando con análisis MCP..."
        except Exception as e:
            return f"⚠️ Error: {str(e)}\n\nContinuando con análisis MCP..."
    
    def try_chat_api(self, prompt):
        """Intentar con la API de chat de Ollama"""
        try:
            chat_payload = {
                "model": "gemma3:4b",
                "messages": [{"role": "user", "content": prompt}],
                "stream": False
            }
            response = requests.post("http://127.0.0.1:11434/api/chat", 
                                   json=chat_payload, timeout=50)
            response.raise_for_status()
            result = response.json()
            return result.get("message", {}).get("content", "No se pudo obtener una respuesta.")
        except:
            return "❌ Ambas APIs de Ollama no están disponibles. Usando modo local."
    
    def build_mcp_prompt(self, message: str, mcp_result: Dict) -> str:
        """Construir prompt con contexto MCP para Gemma3:4b"""
        tool_used = mcp_result.get("tool_used", "unknown")
        result_data = mcp_result.get("result", {})
        
        prompt = f"""
Eres un asistente financiero inteligente usando el protocolo MCP (Model Context Protocol).

CONTEXTO MCP:
- Herramienta utilizada: {tool_used}
- Usuario ID: {self.current_user}
- Total de transacciones: {len(self.user_data)}
- Datos procesados: {json.dumps(result_data, indent=2, ensure_ascii=False)}

PREGUNTA DEL USUARIO: {message}

INSTRUCCIONES:
1. Analiza los datos proporcionados por MCP
2. Proporciona una respuesta útil y clara en español
3. Incluye insights relevantes basados en los datos
4. Sé conciso pero informativo
5. Usa emojis apropiados para hacer la respuesta más amigable

Responde como un experto financiero:
        """
        
        return prompt
    
    def format_mcp_response(self, mcp_result: Dict) -> str:
        """Formatear respuesta MCP para mostrar al usuario"""
        tool_used = mcp_result.get("tool_used", "Análisis")
        result_data = mcp_result.get("result", {})
        
        response = f"🛠️ **{tool_used.upper()}** - Resultados:\n\n"
        
        if tool_used == "get_financial_summary":
            response += f"💰 **Ingresos totales**: ${result_data.get('total_income', 0):,.2f}\n"
            response += f"💸 **Gastos totales**: ${result_data.get('total_expenses', 0):,.2f}\n"
            response += f"⚖️ **Balance neto**: ${result_data.get('net_balance', 0):,.2f}\n"
            response += f"📊 **Total transacciones**: {result_data.get('transaction_count', 0)}\n"
            response += f"📈 **Transacción promedio**: ${result_data.get('average_transaction', 0):,.2f}\n"
            
            balance = result_data.get('net_balance', 0)
            if balance > 0:
                response += "\n✅ **Situación financiera**: Positiva"
            else:
                response += "\n⚠️ **Situación financiera**: Requiere atención"
        
        elif tool_used == "analyze_expenses":
            expenses = result_data.get('expenses_by_category', {})
            response += "**Gastos por categoría**:\n"
            for category, data in expenses.items():
                amount = data.get('amount', 0)
                percentage = data.get('percentage', 0)
                response += f"  • {category}: ${amount:,.2f} ({percentage:.1f}%)\n"
            
            response += f"\n💸 **Total gastos**: ${result_data.get('total_expenses', 0):,.2f}\n"
            response += f"📋 **Número de gastos**: {result_data.get('expense_count', 0)}"
        
        elif tool_used == "compare_income_expenses":
            response += f"📈 **Ingresos**: ${result_data.get('total_income', 0):,.2f}\n"
            response += f"📉 **Gastos**: ${result_data.get('total_expenses', 0):,.2f}\n"
            response += f"📊 **Diferencia**: ${result_data.get('difference', 0):,.2f}\n"
            response += f"🔢 **Ratio**: {result_data.get('ratio', 0):.2f}\n"
            
            if result_data.get('is_positive', False):
                response += "\n✅ **Balance**: Positivo (ingresos > gastos)"
            else:
                response += "\n⚠️ **Balance**: Negativo (gastos > ingresos)"
        
        elif tool_used == "categorical_analysis":
            insights = result_data.get('insights', [])
            response += "💡 **Insights**:\n"
            for insight in insights:
                response += f"  • {insight}\n"
            
            response += f"\n📂 **Categorías analizadas**: {result_data.get('total_categories', 0)}"
        
        elif tool_used == "trend_analysis":
            monthly_data = result_data.get('monthly_data', {})
            response += "📈 **Tendencias mensuales**:\n"
            for month, data in sorted(monthly_data.items()):
                response += f"  • {month}: Ingresos=${data['income']:,.2f}, Gastos=${data['expenses']:,.2f}\n"
            
            insights = result_data.get('trend_insights', [])
            if insights:
                response += "\n🔍 **Análisis de tendencias**:\n"
                for insight in insights:
                    response += f"  • {insight}\n"
        
        else:
            response += f"Datos procesados: {json.dumps(result_data, indent=2, ensure_ascii=False)}"
        
        return response
    
    # Métodos MCP para los botones de herramientas
    def mcp_financial_summary(self):
        result = self.mcp_client._execute_tool("get_financial_summary", {"user_id": self.current_user})
        response = self.format_mcp_response(result)
        self.display_message("MCP Tool", response)
    
    def mcp_expense_analysis(self):
        result = self.mcp_client._execute_tool("analyze_expenses", {"user_id": self.current_user})
        response = self.format_mcp_response(result)
        self.display_message("MCP Tool", response)
    
    def mcp_income_comparison(self):
        result = self.mcp_client._execute_tool("compare_income_expenses", {"user_id": self.current_user})
        response = self.format_mcp_response(result)
        self.display_message("MCP Tool", response)
    
    def mcp_transaction_history(self):
        result = self.mcp_client._execute_tool("get_transaction_history", {"user_id": self.current_user, "limit": 8})
        response = self.format_mcp_response(result)
        self.display_message("MCP Tool", response)
    
    def mcp_categorical_analysis(self):
        result = self.mcp_client._execute_tool("categorical_analysis", {"user_id": self.current_user})
        response = self.format_mcp_response(result)
        self.display_message("MCP Tool", response)
    
    def mcp_trend_analysis(self):
        result = self.mcp_client._execute_tool("trend_analysis", {"user_id": self.current_user, "period": "monthly"})
        response = self.format_mcp_response(result)
        self.display_message("MCP Tool", response)
    
    # Métodos de UI
    def clear_window(self):
        for widget in self.root.winfo_children():
            widget.destroy()
    
    def show_typing_indicator(self):
        self.chat_display.config(state=tk.NORMAL)
        self.chat_display.insert(tk.END, "\n🤖 Gemma3:4b está procesando...\n")
        self.chat_display.see(tk.END)
        self.chat_display.config(state=tk.DISABLED)
    
    def hide_typing_indicator(self, response):
        self.chat_display.config(state=tk.NORMAL)
        self.chat_display.delete("end-2l", "end-1l")
        self.display_message("Gemma3:4b", response)
    
    def display_message(self, sender, message):
        self.chat_display.config(state=tk.NORMAL)
        
        # Añadir timestamp
        timestamp = datetime.now().strftime("%H:%M")
        
        # Formatear mensaje con colores diferentes
        if sender == "Tú":
            self.chat_display.insert(tk.END, f"🕒 {timestamp}\n", "timestamp")
            self.chat_display.insert(tk.END, f"👤 {sender}: ", "user")
            self.chat_display.insert(tk.END, f"{message}\n\n", "user_message")
        elif sender == "Gemma3:4b":
            self.chat_display.insert(tk.END, f"🕒 {timestamp}\n", "timestamp")
            self.chat_display.insert(tk.END, f"🤖 {sender}: ", "ai")
            self.chat_display.insert(tk.END, f"{message}\n\n", "ai_message")
        else:
            self.chat_display.insert(tk.END, f"🕒 {timestamp}\n", "timestamp")
            self.chat_display.insert(tk.END, f"🔧 {sender}: ", "system")
            self.chat_display.insert(tk.END, f"{message}\n\n", "system_message")
        
        self.chat_display.see(tk.END)
        self.chat_display.config(state=tk.DISABLED)
        
        # Guardar en historial
        self.chat_history.append({
            "sender": sender, 
            "message": message, 
            "timestamp": datetime.now()
        })

def main():
    root = tk.Tk()
    app = ChatBotApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()
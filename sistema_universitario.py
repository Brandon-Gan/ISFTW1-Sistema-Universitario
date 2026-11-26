import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
import hashlib
import secrets
from pathlib import Path
from datetime import date


# ==========================================================
# CONFIGURACIÓN GENERAL Y COLORES
# ==========================================================

DB_PATH = Path(__file__).with_name("sistema_universitario.db")

NAVY = "#142B4A"
NAVY_LIGHT = "#203D60"
GOLD = "#C6A15B"
IVORY = "#F5F2E9"
WHITE = "#FFFFFF"
TEXT = "#263445"
MUTED = "#718096"
BORDER = "#DCE2E8"
GREEN = "#287A59"
RED = "#B54747"


def hash_password(password):
    """Genera un hash SHA-256 para las contraseñas de demostración."""
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


# ==========================================================
# BASE DE DATOS
# ==========================================================

class Database:

    def __init__(self, path=DB_PATH):
        self.path = path
        self.initialize()

    def connect(self):
        con = sqlite3.connect(self.path)
        con.execute("PRAGMA foreign_keys = ON")
        return con

    def initialize(self):
        with self.connect() as con:
            cur = con.cursor()

            cur.executescript("""
                CREATE TABLE IF NOT EXISTS Usuario (
                    id_usuario INTEGER PRIMARY KEY AUTOINCREMENT,
                    nombre TEXT NOT NULL,
                    correo TEXT NOT NULL UNIQUE,
                    password_hash TEXT NOT NULL,
                    rol TEXT NOT NULL,
                    estado TEXT NOT NULL DEFAULT 'Activo'
                );

                CREATE TABLE IF NOT EXISTS Estudiante (
                    matricula TEXT PRIMARY KEY,
                    id_usuario INTEGER NOT NULL UNIQUE,
                    carrera TEXT NOT NULL,
                    semestre INTEGER NOT NULL,
                    FOREIGN KEY(id_usuario) REFERENCES Usuario(id_usuario)
                );

                CREATE TABLE IF NOT EXISTS Docente (
                    id_docente INTEGER PRIMARY KEY AUTOINCREMENT,
                    id_usuario INTEGER NOT NULL UNIQUE,
                    numero_empleado TEXT NOT NULL UNIQUE,
                    especialidad TEXT DEFAULT '',
                    departamento TEXT DEFAULT '',
                    FOREIGN KEY(id_usuario) REFERENCES Usuario(id_usuario)
                );

                CREATE TABLE IF NOT EXISTS Materia (
                    id_materia INTEGER PRIMARY KEY AUTOINCREMENT,
                    nombre TEXT NOT NULL,
                    creditos INTEGER NOT NULL,
                    id_docente INTEGER,
                    FOREIGN KEY(id_docente) REFERENCES Docente(id_docente)
                );

                CREATE TABLE IF NOT EXISTS Inscripcion (
                    id_inscripcion INTEGER PRIMARY KEY AUTOINCREMENT,
                    matricula TEXT NOT NULL,
                    id_materia INTEGER NOT NULL,
                    periodo TEXT NOT NULL,
                    fecha_inscripcion TEXT NOT NULL,
                    estado TEXT NOT NULL DEFAULT 'Activa',
                    FOREIGN KEY(matricula) REFERENCES Estudiante(matricula),
                    FOREIGN KEY(id_materia) REFERENCES Materia(id_materia),
                    UNIQUE(matricula, id_materia, periodo)
                );

                CREATE TABLE IF NOT EXISTS Calificacion (
                    id_calificacion INTEGER PRIMARY KEY AUTOINCREMENT,
                    id_inscripcion INTEGER NOT NULL UNIQUE,
                    valor REAL NOT NULL CHECK(valor >= 0 AND valor <= 10),
                    fecha_registro TEXT NOT NULL,
                    FOREIGN KEY(id_inscripcion) REFERENCES Inscripcion(id_inscripcion)
                );

                CREATE TABLE IF NOT EXISTS SolicitudTramite (
                    id_solicitud INTEGER PRIMARY KEY AUTOINCREMENT,
                    matricula TEXT NOT NULL,
                    tipo_tramite TEXT NOT NULL,
                    folio TEXT NOT NULL UNIQUE,
                    fecha_solicitud TEXT NOT NULL,
                    estado TEXT NOT NULL DEFAULT 'Recibida',
                    FOREIGN KEY(matricula) REFERENCES Estudiante(matricula)
                );

                CREATE TABLE IF NOT EXISTS Adeudo (
                    id_adeudo INTEGER PRIMARY KEY AUTOINCREMENT,
                    matricula TEXT NOT NULL,
                    concepto TEXT NOT NULL,
                    monto REAL NOT NULL CHECK(monto >= 0),
                    estado TEXT NOT NULL DEFAULT 'Pendiente',
                    FOREIGN KEY(matricula) REFERENCES Estudiante(matricula)
                );
            """)

            self.seed_demo_data(con)

    def seed_demo_data(self, con):
        cur = con.cursor()

        cur.execute("SELECT COUNT(*) FROM Usuario")
        if cur.fetchone()[0] > 0:
            return

        users = [
            (
                "Carlos Estudiante",
                "estudiante@uni.mx",
                hash_password("Estudiante123"),
                "Estudiante",
                "Activo"
            ),
            (
                "Ana Estudiante",
                "ana@uni.mx",
                hash_password("Estudiante123"),
                "Estudiante",
                "Activo"
            ),
            (
                "María Docente",
                "docente@uni.mx",
                hash_password("Docente123"),
                "Docente",
                "Activo"
            ),
            (
                "Personal de Trámites",
                "tramites@uni.mx",
                hash_password("Admin123"),
                "Administrativo",
                "Activo"
            ),
            (
                "Administrador General",
                "admin@uni.mx",
                hash_password("Admin123"),
                "Administrador",
                "Activo"
            )
        ]

        cur.executemany(
            """
            INSERT INTO Usuario(nombre, correo, password_hash, rol, estado)
            VALUES(?,?,?,?,?)
            """,
            users
        )

        user_ids = {
            correo: cur.execute(
                "SELECT id_usuario FROM Usuario WHERE correo=?",
                (correo,)
            ).fetchone()[0]
            for _, correo, *_ in users
        }

        cur.execute(
            """
            INSERT INTO Estudiante(matricula,id_usuario,carrera,semestre)
            VALUES(?,?,?,?)
            """,
            ("A001", user_ids["estudiante@uni.mx"],
             "Ingeniería en Sistemas", 5)
        )

        cur.execute(
            """
            INSERT INTO Estudiante(matricula,id_usuario,carrera,semestre)
            VALUES(?,?,?,?)
            """,
            ("A002", user_ids["ana@uni.mx"],
             "Administración", 3)
        )

        cur.execute(
            """
            INSERT INTO Docente(
                id_usuario,numero_empleado,especialidad,departamento
            )
            VALUES(?,?,?,?)
            """,
            (
                user_ids["docente@uni.mx"],
                "D001",
                "Programación",
                "Sistemas"
            )
        )

        teacher_id = cur.lastrowid

        cur.execute(
            "INSERT INTO Materia(nombre,creditos,id_docente) VALUES(?,?,?)",
            ("Programación", 8, teacher_id)
        )
        programming_id = cur.lastrowid

        cur.execute(
            "INSERT INTO Materia(nombre,creditos,id_docente) VALUES(?,?,?)",
            ("Bases de datos", 7, teacher_id)
        )
        databases_id = cur.lastrowid

        for matricula, materia_id in [
            ("A001", programming_id),
            ("A001", databases_id),
            ("A002", programming_id)
        ]:
            cur.execute(
                """
                INSERT INTO Inscripcion(
                    matricula,id_materia,periodo,fecha_inscripcion,estado
                )
                VALUES(?,?,?,?,?)
                """,
                (
                    matricula,
                    materia_id,
                    "2026-2",
                    date.today().isoformat(),
                    "Activa"
                )
            )

        insc = cur.execute(
            """
            SELECT id_inscripcion FROM Inscripcion
            WHERE matricula='A001' AND id_materia=?
            """,
            (programming_id,)
        ).fetchone()[0]

        cur.execute(
            """
            INSERT INTO Calificacion(id_inscripcion,valor,fecha_registro)
            VALUES(?,?,?)
            """,
            (insc, 9.2, date.today().isoformat())
        )

        cur.execute(
            """
            INSERT INTO Adeudo(matricula,concepto,monto,estado)
            VALUES(?,?,?,?)
            """,
            ("A001", "Credencial institucional", 150.00, "Pendiente")
        )

        cur.execute(
            """
            INSERT INTO SolicitudTramite(
                matricula,tipo_tramite,folio,fecha_solicitud,estado
            )
            VALUES(?,?,?,?,?)
            """,
            (
                "A001",
                "Constancia de estudios",
                "UNI-DEMO-001",
                date.today().isoformat(),
                "En revisión"
            )
        )


# ==========================================================
# APLICACIÓN PRINCIPAL
# ==========================================================

class UniversityApp:

    def __init__(self, root):
        self.root = root
        self.root.title("Sistema Universitario")
        self.root.geometry("1100x720")
        self.root.minsize(900, 600)
        self.root.configure(bg=IVORY)

        self.db = Database()
        self.current_user = None
        self.current_student = None
        self.current_teacher = None

        self.style = ttk.Style()

        try:
            self.style.theme_use("clam")
        except tk.TclError:
            pass

        self.configure_styles()
        self.show_login()

    # ------------------------------------------------------
    # ESTILOS VISUALES
    # ------------------------------------------------------

    def configure_styles(self):

        self.style.configure(
            ".",
            font=("Segoe UI", 10),
            background=IVORY,
            foreground=TEXT
        )

        self.style.configure(
            "TFrame",
            background=IVORY
        )

        self.style.configure(
            "TLabel",
            background=IVORY,
            foreground=TEXT,
            font=("Segoe UI", 10)
        )

        self.style.configure(
            "Title.TLabel",
            background=NAVY,
            foreground=WHITE,
            font=("Segoe UI", 19, "bold")
        )

        self.style.configure(
            "Subtitle.TLabel",
            background=NAVY,
            foreground="#DCE5EF",
            font=("Segoe UI", 10)
        )

        self.style.configure(
            "Section.TLabel",
            background=IVORY,
            foreground=NAVY,
            font=("Segoe UI", 15, "bold")
        )

        self.style.configure(
            "TButton",
            background=NAVY,
            foreground=WHITE,
            padding=(14, 9),
            borderwidth=0,
            font=("Segoe UI", 10, "bold")
        )

        self.style.map(
            "TButton",
            background=[
                ("active", NAVY_LIGHT),
                ("pressed", GOLD)
            ],
            foreground=[
                ("pressed", NAVY),
                ("active", WHITE)
            ]
        )

        self.style.configure(
            "Gold.TButton",
            background=GOLD,
            foreground=NAVY,
            padding=(14, 9),
            font=("Segoe UI", 10, "bold")
        )

        self.style.map(
            "Gold.TButton",
            background=[
                ("active", "#D7B875"),
                ("pressed", "#B38D49")
            ]
        )

        self.style.configure(
            "TEntry",
            fieldbackground=WHITE,
            foreground=TEXT,
            padding=8,
            bordercolor=BORDER,
            lightcolor=BORDER,
            darkcolor=BORDER
        )

        self.style.configure(
            "TCombobox",
            fieldbackground=WHITE,
            background=WHITE,
            foreground=TEXT,
            padding=7
        )

        self.style.map(
            "TCombobox",
            fieldbackground=[("readonly", WHITE)],
            foreground=[("readonly", TEXT)]
        )

        self.style.configure(
            "TNotebook",
            background=IVORY,
            borderwidth=0,
            tabmargins=(4, 5, 4, 0)
        )

        self.style.configure(
            "TNotebook.Tab",
            background="#E4E8ED",
            foreground=NAVY,
            padding=(18, 11),
            font=("Segoe UI", 10, "bold")
        )

        self.style.map(
            "TNotebook.Tab",
            background=[
                ("selected", NAVY),
                ("active", "#D5DDE6")
            ],
            foreground=[
                ("selected", WHITE),
                ("active", NAVY)
            ]
        )

        self.style.configure(
            "Treeview",
            background=WHITE,
            fieldbackground=WHITE,
            foreground=TEXT,
            rowheight=30,
            bordercolor=BORDER,
            font=("Segoe UI", 9)
        )

        self.style.configure(
            "Treeview.Heading",
            background=NAVY,
            foreground=WHITE,
            padding=9,
            font=("Segoe UI", 9, "bold")
        )

        self.style.map(
            "Treeview",
            background=[("selected", "#DCE6F1")],
            foreground=[("selected", NAVY)]
        )

        self.style.configure(
            "TLabelframe",
            background=IVORY,
            bordercolor=BORDER
        )

        self.style.configure(
            "TLabelframe.Label",
            background=IVORY,
            foreground=NAVY,
            font=("Segoe UI", 10, "bold")
        )

        self.style.configure(
            "Vertical.TScrollbar",
            background="#D5DDE6",
            troughcolor=IVORY,
            bordercolor=IVORY
        )

    # ------------------------------------------------------
    # LIMPIAR VENTANA
    # ------------------------------------------------------

    def clear(self):
        for widget in self.root.winfo_children():
            widget.destroy()

    # ------------------------------------------------------
    # INICIO DE SESIÓN
    # ------------------------------------------------------

   
    def show_login(self):
        self.clear()
        self.root.configure(bg=IVORY)

        background = tk.Frame(self.root, bg=IVORY)
        background.pack(fill="both", expand=True)

        card = tk.Frame(
            background,
            bg=WHITE,
            highlightbackground=BORDER,
            highlightthickness=1
        )
        card.place(
            relx=0.5,
            rely=0.5,
            anchor="center",
            relwidth=0.95,
            relheight=0.95
        )

        top = tk.Frame(card, bg=NAVY, height=145)
        top.pack(fill="x")
        top.pack_propagate(False)

        tk.Label(
            top,
            text="SISTEMA UNIVERSITARIO",
            bg=NAVY,
            fg=WHITE,
            font=("Segoe UI", 21, "bold")
        ).pack(pady=(28, 8))

        tk.Label(
            top,
            text="PLATAFORMA DE GESTIÓN ACADÉMICA Y TRÁMITES",
            bg=NAVY,
            fg="#DCE5EF",
            font=("Segoe UI", 9)
        ).pack()

        tk.Frame(card, bg=GOLD, height=4).pack(fill="x")

        content = tk.Frame(card, bg=WHITE, padx=48, pady=24)
        content.pack(fill="both", expand=True)

        tk.Label(
            content,
            text="Bienvenido",
            bg=WHITE,
            fg=NAVY,
            font=("Segoe UI", 17, "bold")
        ).pack(anchor="w")

        tk.Label(
            content,
            text="Ingresa tus datos institucionales para continuar.",
            bg=WHITE,
            fg=MUTED,
            font=("Segoe UI", 9)
        ).pack(anchor="w", pady=(4, 18))

        tk.Label(
            content,
            text="Correo institucional",
            bg=WHITE,
            fg=TEXT,
            font=("Segoe UI", 9, "bold")
        ).pack(anchor="w")

        self.email_entry = ttk.Entry(content, width=45)
        self.email_entry.pack(fill="x", pady=(6, 15), ipady=3)

        tk.Label(
            content,
            text="Contraseña",
            bg=WHITE,
            fg=TEXT,
            font=("Segoe UI", 9, "bold")
        ).pack(anchor="w")

        self.password_entry = ttk.Entry(content, width=45, show="*")
        self.password_entry.pack(fill="x", pady=(6, 15), ipady=3)

        self.password_entry.bind(
            "<Return>",
            lambda _event: self.login()
        )

        ttk.Button(
            content,
            text="INICIAR SESIÓN",
            style="Gold.TButton",
            command=self.login
        ).pack(fill="x", pady=(5, 10), ipady=3)

        # Cuentas de demostración desplegables
        accounts = {
            "Estudiante": ("estudiante@uni.mx", "Estudiante123"),
            "Docente": ("docente@uni.mx", "Docente123"),
            "Administrativo": ("tramites@uni.mx", "Admin123"),
            "Administrador": ("admin@uni.mx", "Admin123")
        }

        accounts_visible = tk.BooleanVar(value=False)

        accounts_button = ttk.Button(
            content,
            text="CUENTAS DE DEMOSTRACIÓN ▼",
            command=lambda: toggle_accounts()
        )
        accounts_button.pack(fill="x", pady=(5, 5))

        accounts_frame = tk.Frame(content, bg=WHITE)

        def select_account(account):
            email, password = accounts[account]

            self.email_entry.delete(0, tk.END)
            self.email_entry.insert(0, email)

            self.password_entry.delete(0, tk.END)
            self.password_entry.insert(0, password)

            accounts_frame.pack_forget()
            accounts_visible.set(False)
            accounts_button.config(text="CUENTAS DE DEMOSTRACIÓN ▼")

        def toggle_accounts():
            if accounts_visible.get():
                accounts_frame.pack_forget()
                accounts_visible.set(False)
                accounts_button.config(text="CUENTAS DE DEMOSTRACIÓN ▼")
            else:
                accounts_frame.pack(fill="x", pady=(3, 5))
                accounts_visible.set(True)
                accounts_button.config(text="CUENTAS DE DEMOSTRACIÓN ▲")

        for account in accounts:
            ttk.Button(
                accounts_frame,
                text=account,
                command=lambda name=account: select_account(name)
            ).pack(fill="x", pady=2)

        self.email_entry.focus_set()


    # ------------------------------------------------------
    # VALIDACIÓN DE ACCESO
    # ------------------------------------------------------

    def login(self):
        email = self.email_entry.get().strip().lower()
        password = self.password_entry.get()

        if not email or not password:
            messagebox.showwarning(
                "Datos incompletos",
                "Escribe el correo y la contraseña."
            )
            return

        with self.db.connect() as con:
            row = con.execute(
                """
                SELECT id_usuario,nombre,correo,rol,estado
                FROM Usuario
                WHERE correo=? AND password_hash=?
                """,
                (email, hash_password(password))
            ).fetchone()

        if not row:
            messagebox.showerror(
                "Acceso denegado",
                "El correo o la contraseña son incorrectos."
            )
            return

        if row[4] != "Activo":
            messagebox.showerror(
                "Cuenta inactiva",
                "La cuenta se encuentra inactiva."
            )
            return

        self.current_user = {
            "id": row[0],
            "nombre": row[1],
            "correo": row[2],
            "rol": row[3]
        }

        self.current_student = None
        self.current_teacher = None

        with self.db.connect() as con:

            if row[3] == "Estudiante":
                student = con.execute(
                    "SELECT matricula FROM Estudiante WHERE id_usuario=?",
                    (row[0],)
                ).fetchone()

                self.current_student = student[0] if student else None

            elif row[3] == "Docente":
                teacher = con.execute(
                    "SELECT id_docente FROM Docente WHERE id_usuario=?",
                    (row[0],)
                ).fetchone()

                self.current_teacher = teacher[0] if teacher else None

        if row[3] == "Estudiante" and not self.current_student:
            messagebox.showerror(
                "Perfil incompleto",
                "La cuenta no tiene un perfil de estudiante."
            )
            return

        if row[3] == "Docente" and not self.current_teacher:
            messagebox.showerror(
                "Perfil incompleto",
                "La cuenta no tiene un perfil de docente."
            )
            return

        self.show_dashboard()

    # ------------------------------------------------------
    # PANEL PRINCIPAL
    # ------------------------------------------------------

    def show_dashboard(self):
        self.clear()
        self.root.configure(bg=IVORY)

        header = tk.Frame(self.root, bg=NAVY, height=82)
        header.pack(fill="x")
        header.pack_propagate(False)

        left = tk.Frame(header, bg=NAVY)
        left.pack(side="left", padx=24, pady=12)

        tk.Label(
            left,
            text="SISTEMA UNIVERSITARIO",
            bg=NAVY,
            fg=WHITE,
            font=("Segoe UI", 16, "bold")
        ).pack(anchor="w")

        tk.Label(
            left,
            text="Gestión académica y administrativa",
            bg=NAVY,
            fg="#DCE5EF",
            font=("Segoe UI", 8)
        ).pack(anchor="w")

        right = tk.Frame(header, bg=NAVY)
        right.pack(side="right", padx=22)

        tk.Label(
            right,
            text=f"{self.current_user['nombre']}  |  {self.current_user['rol']}",
            bg=NAVY,
            fg=WHITE,
            font=("Segoe UI", 9, "bold")
        ).pack(side="left", padx=12)

        ttk.Button(
            right,
            text="Cerrar sesión",
            command=self.logout
        ).pack(side="right")

        tk.Frame(self.root, bg=GOLD, height=4).pack(fill="x")

        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(
            fill="both",
            expand=True,
            padx=20,
            pady=18
        )

        role = self.current_user["rol"]

        if role == "Estudiante":
            self.build_student_tabs()

        elif role == "Docente":
            self.build_teacher_tabs()

        elif role == "Administrativo":
            self.build_admin_requests_tab()

        elif role == "Administrador":
            self.build_admin_tabs()

    def logout(self):
        self.current_user = None
        self.current_student = None
        self.current_teacher = None
        self.show_login()

    # ------------------------------------------------------
    # PESTAÑAS Y TABLAS
    # ------------------------------------------------------

    def add_tab(self, title):
        frame = ttk.Frame(self.notebook, padding=18)
        self.notebook.add(frame, text=title)
        return frame

    def make_tree(self, parent, columns, headings):
        wrap = ttk.Frame(parent)
        wrap.pack(fill="both", expand=True, pady=10)

        tree = ttk.Treeview(
            wrap,
            columns=columns,
            show="headings",
            height=13
        )

        for col, heading in zip(columns, headings):
            tree.heading(col, text=heading)
            tree.column(col, width=145, anchor="center")

        yscroll = ttk.Scrollbar(
            wrap,
            orient="vertical",
            command=tree.yview
        )

        tree.configure(yscrollcommand=yscroll.set)

        tree.pack(side="left", fill="both", expand=True)
        yscroll.pack(side="right", fill="y")

        return tree

    # ------------------------------------------------------
    # FUNCIONES DEL ESTUDIANTE
    # ------------------------------------------------------

    def build_student_tabs(self):

        frame = self.add_tab("Materias")

        ttk.Label(
            frame,
            text="Materias inscritas",
            style="Section.TLabel"
        ).pack(anchor="w")

        self.student_subject_tree = self.make_tree(
            frame,
            ("materia", "creditos", "docente", "periodo", "estado"),
            ("Materia", "Créditos", "Docente", "Periodo", "Estado")
        )

        self.refresh_student_subjects()

        frame = self.add_tab("Calificaciones")

        ttk.Label(
            frame,
            text="Historial de calificaciones",
            style="Section.TLabel"
        ).pack(anchor="w")

        self.student_grade_tree = self.make_tree(
            frame,
            ("materia", "valor", "fecha"),
            ("Materia", "Calificación", "Fecha de registro")
        )

        self.refresh_student_grades()

        frame = self.add_tab("Adeudos")

        ttk.Label(
            frame,
            text="Adeudos registrados",
            style="Section.TLabel"
        ).pack(anchor="w")

        self.student_debt_tree = self.make_tree(
            frame,
            ("concepto", "monto", "estado"),
            ("Concepto", "Monto", "Estado")
        )

        self.refresh_student_debts()

        frame = self.add_tab("Trámites")

        ttk.Label(
            frame,
            text="Solicitar una constancia o trámite",
            style="Section.TLabel"
        ).pack(anchor="w")

        form = ttk.Frame(frame)
        form.pack(fill="x", pady=12)

        ttk.Label(
            form,
            text="Tipo de trámite:"
        ).pack(side="left")

        self.request_type = ttk.Combobox(
            form,
            state="readonly",
            width=32,
            values=(
                "Constancia de estudios",
                "Historial académico",
                "Reposición de credencial"
            )
        )

        self.request_type.pack(side="left", padx=10)

        ttk.Button(
            form,
            text="Enviar solicitud",
            style="Gold.TButton",
            command=self.create_request
        ).pack(side="left")

        ttk.Label(
            frame,
            text="Mis solicitudes",
            style="Section.TLabel"
        ).pack(anchor="w", pady=(15, 0))

        self.student_request_tree = self.make_tree(
            frame,
            ("folio", "tipo", "fecha", "estado"),
            ("Folio", "Trámite", "Fecha", "Estado")
        )

        self.refresh_student_requests()

    def refresh_student_subjects(self):
        self.clear_tree(self.student_subject_tree)

        with self.db.connect() as con:
            rows = con.execute(
                """
                SELECT m.nombre,m.creditos,
                       COALESCE(u.nombre,'Sin asignar'),
                       i.periodo,i.estado
                FROM Inscripcion i
                JOIN Materia m ON m.id_materia=i.id_materia
                LEFT JOIN Docente d ON d.id_docente=m.id_docente
                LEFT JOIN Usuario u ON u.id_usuario=d.id_usuario
                WHERE i.matricula=?
                ORDER BY m.nombre
                """,
                (self.current_student,)
            ).fetchall()

        for row in rows:
            self.student_subject_tree.insert(
                "",
                "end",
                values=row
            )

    def refresh_student_grades(self):
        self.clear_tree(self.student_grade_tree)

        with self.db.connect() as con:
            rows = con.execute(
                """
                SELECT m.nombre,c.valor,c.fecha_registro
                FROM Calificacion c
                JOIN Inscripcion i ON i.id_inscripcion=c.id_inscripcion
                JOIN Materia m ON m.id_materia=i.id_materia
                WHERE i.matricula=?
                ORDER BY m.nombre
                """,
                (self.current_student,)
            ).fetchall()

        for row in rows:
            self.student_grade_tree.insert(
                "",
                "end",
                values=row
            )

    def refresh_student_debts(self):
        self.clear_tree(self.student_debt_tree)

        with self.db.connect() as con:
            rows = con.execute(
                """
                SELECT concepto,printf('$%.2f',monto),estado
                FROM Adeudo
                WHERE matricula=?
                ORDER BY id_adeudo DESC
                """,
                (self.current_student,)
            ).fetchall()

        for row in rows:
            self.student_debt_tree.insert(
                "",
                "end",
                values=row
            )

    def refresh_student_requests(self):
        self.clear_tree(self.student_request_tree)

        with self.db.connect() as con:
            rows = con.execute(
                """
                SELECT folio,tipo_tramite,fecha_solicitud,estado
                FROM SolicitudTramite
                WHERE matricula=?
                ORDER BY id_solicitud DESC
                """,
                (self.current_student,)
            ).fetchall()

        for row in rows:
            self.student_request_tree.insert(
                "",
                "end",
                values=row
            )

    def create_request(self):
        kind = self.request_type.get().strip()

        if not kind:
            messagebox.showwarning(
                "Validación",
                "Selecciona un tipo de trámite."
            )
            return

        folio = "UNI-" + secrets.token_hex(4).upper()

        try:
            with self.db.connect() as con:
                con.execute(
                    """
                    INSERT INTO SolicitudTramite(
                        matricula,tipo_tramite,folio,fecha_solicitud,estado
                    )
                    VALUES(?,?,?,?,?)
                    """,
                    (
                        self.current_student,
                        kind,
                        folio,
                        date.today().isoformat(),
                        "Recibida"
                    )
                )

            self.refresh_student_requests()
            self.request_type.set("")

            messagebox.showinfo(
                "Solicitud registrada",
                f"Tu solicitud se registró.\nFolio: {folio}"
            )

        except sqlite3.Error as exc:
            messagebox.showerror(
                "Error",
                f"No se pudo registrar la solicitud:\n{exc}"
            )
                # ------------------------------------------------------
    # FUNCIONES DEL DOCENTE
    # ------------------------------------------------------

    def build_teacher_tabs(self):

        frame = self.add_tab("Mis grupos")

        ttk.Label(
            frame,
            text="Materias y grupos asignados",
            style="Section.TLabel"
        ).pack(anchor="w")

        self.teacher_group_tree = self.make_tree(
            frame,
            ("materia", "creditos", "estudiantes"),
            ("Materia", "Créditos", "Estudiantes inscritos")
        )

        self.refresh_teacher_groups()

        frame = self.add_tab("Registrar calificación")

        ttk.Label(
            frame,
            text="Registro de calificaciones",
            style="Section.TLabel"
        ).pack(anchor="w")

        form = ttk.Frame(frame)
        form.pack(anchor="w", pady=15)

        ttk.Label(
            form,
            text="Estudiante inscrito:"
        ).grid(row=0, column=0, sticky="w", pady=8)

        self.grade_student_combo = ttk.Combobox(
            form,
            width=58,
            state="readonly"
        )

        self.grade_student_combo.grid(
            row=0,
            column=1,
            padx=10,
            pady=8
        )

        ttk.Label(
            form,
            text="Calificación (0 a 10):"
        ).grid(row=1, column=0, sticky="w", pady=8)

        self.grade_entry = ttk.Entry(form, width=20)

        self.grade_entry.grid(
            row=1,
            column=1,
            sticky="w",
            padx=10,
            pady=8
        )

        ttk.Button(
            form,
            text="Guardar calificación",
            style="Gold.TButton",
            command=self.save_grade
        ).grid(
            row=2,
            column=1,
            sticky="w",
            padx=10,
            pady=12
        )

        ttk.Label(
            frame,
            text="La calificación debe ser numérica y estar entre 0 y 10."
        ).pack(anchor="w")

        self.grade_options = {}
        self.refresh_grade_options()

        frame = self.add_tab("Reporte")

        ttk.Label(
            frame,
            text="Resumen de calificaciones",
            style="Section.TLabel"
        ).pack(anchor="w")

        ttk.Button(
            frame,
            text="Generar reporte",
            style="Gold.TButton",
            command=self.teacher_report
        ).pack(anchor="w", pady=12)

        self.teacher_report_text = tk.Text(
            frame,
            height=18,
            wrap="word",
            bg=WHITE,
            fg=TEXT,
            font=("Segoe UI", 10),
            relief="flat",
            padx=12,
            pady=12,
            highlightbackground=BORDER,
            highlightthickness=1
        )

        self.teacher_report_text.pack(
            fill="both",
            expand=True
        )

    def refresh_teacher_groups(self):
        self.clear_tree(self.teacher_group_tree)

        with self.db.connect() as con:
            rows = con.execute(
                """
                SELECT m.nombre,m.creditos,COUNT(i.id_inscripcion)
                FROM Materia m
                LEFT JOIN Inscripcion i ON i.id_materia=m.id_materia
                WHERE m.id_docente=?
                GROUP BY m.id_materia
                """,
                (self.current_teacher,)
            ).fetchall()

        for row in rows:
            self.teacher_group_tree.insert(
                "",
                "end",
                values=row
            )

    def refresh_grade_options(self):
        with self.db.connect() as con:
            rows = con.execute(
                """
                SELECT i.id_inscripcion,e.matricula,u.nombre,m.nombre
                FROM Inscripcion i
                JOIN Estudiante e ON e.matricula=i.matricula
                JOIN Usuario u ON u.id_usuario=e.id_usuario
                JOIN Materia m ON m.id_materia=i.id_materia
                WHERE m.id_docente=?
                ORDER BY u.nombre,m.nombre
                """,
                (self.current_teacher,)
            ).fetchall()

        self.grade_options = {
            f"{row[2]} ({row[1]}) - {row[3]}": row[0]
            for row in rows
        }

        self.grade_student_combo["values"] = list(
            self.grade_options.keys()
        )

    def save_grade(self):
        selected = self.grade_student_combo.get()
        raw = self.grade_entry.get().strip()

        if not selected or not raw:
            messagebox.showwarning(
                "Validación",
                "Selecciona un estudiante e introduce una calificación."
            )
            return

        try:
            value = float(raw)

        except ValueError:
            messagebox.showerror(
                "Dato incorrecto",
                "La calificación debe ser un número."
            )
            return

        if not 0 <= value <= 10:
            messagebox.showerror(
                "Fuera de rango",
                "La calificación debe estar entre 0 y 10."
            )
            return

        inscription_id = self.grade_options[selected]

        try:
            with self.db.connect() as con:

                existing = con.execute(
                    """
                    SELECT id_calificacion
                    FROM Calificacion
                    WHERE id_inscripcion=?
                    """,
                    (inscription_id,)
                ).fetchone()

                if existing:
                    con.execute(
                        """
                        UPDATE Calificacion
                        SET valor=?,fecha_registro=?
                        WHERE id_inscripcion=?
                        """,
                        (
                            value,
                            date.today().isoformat(),
                            inscription_id
                        )
                    )

                else:
                    con.execute(
                        """
                        INSERT INTO Calificacion(
                            id_inscripcion,valor,fecha_registro
                        )
                        VALUES(?,?,?)
                        """,
                        (
                            inscription_id,
                            value,
                            date.today().isoformat()
                        )
                    )

            self.grade_entry.delete(0, "end")

            messagebox.showinfo(
                "Correcto",
                "La calificación se guardó correctamente."
            )

        except sqlite3.Error as exc:
            messagebox.showerror(
                "Error",
                f"No se pudo guardar la calificación:\n{exc}"
            )

    def teacher_report(self):
        with self.db.connect() as con:
            rows = con.execute(
                """
                SELECT m.nombre,COUNT(i.id_inscripcion),
                       ROUND(AVG(c.valor),2)
                FROM Materia m
                LEFT JOIN Inscripcion i ON i.id_materia=m.id_materia
                LEFT JOIN Calificacion c ON c.id_inscripcion=i.id_inscripcion
                WHERE m.id_docente=?
                GROUP BY m.id_materia
                """,
                (self.current_teacher,)
            ).fetchall()

        self.teacher_report_text.delete("1.0", "end")

        self.teacher_report_text.insert(
            "end",
            "REPORTE DE MATERIAS\n\n"
        )

        for name, count, average in rows:
            self.teacher_report_text.insert(
                "end",
                (
                    f"Materia: {name}\n"
                    f"Estudiantes inscritos: {count}\n"
                    f"Promedio registrado: "
                    f"{average if average is not None else 'Sin calificaciones'}\n\n"
                )
            )

        if not rows:
            self.teacher_report_text.insert(
                "end",
                "No hay materias asignadas."
            )

    # ------------------------------------------------------
    # GESTIÓN DE TRÁMITES
    # ------------------------------------------------------

    def build_admin_requests_tab(self):

        frame = self.add_tab("Gestión de trámites")

        ttk.Label(
            frame,
            text="Solicitudes de estudiantes",
            style="Section.TLabel"
        ).pack(anchor="w")

        self.admin_request_tree = self.make_tree(
            frame,
            ("id", "folio", "estudiante", "tipo", "fecha", "estado"),
            ("ID", "Folio", "Matrícula", "Trámite", "Fecha", "Estado")
        )

        controls = ttk.Frame(frame)
        controls.pack(fill="x", pady=12)

        ttk.Label(
            controls,
            text="Nuevo estado:"
        ).pack(side="left")

        self.request_status = ttk.Combobox(
            controls,
            state="readonly",
            width=20,
            values=(
                "Recibida",
                "En revisión",
                "Aprobada",
                "Rechazada",
                "Entregada"
            )
        )

        self.request_status.pack(
            side="left",
            padx=8
        )

        ttk.Button(
            controls,
            text="Actualizar solicitud seleccionada",
            style="Gold.TButton",
            command=self.update_request_status
        ).pack(side="left")

        self.refresh_admin_requests()

    def refresh_admin_requests(self):
        self.clear_tree(self.admin_request_tree)

        with self.db.connect() as con:
            rows = con.execute(
                """
                SELECT s.id_solicitud,s.folio,s.matricula,
                       s.tipo_tramite,s.fecha_solicitud,s.estado
                FROM SolicitudTramite s
                ORDER BY s.id_solicitud DESC
                """
            ).fetchall()

        for row in rows:
            self.admin_request_tree.insert(
                "",
                "end",
                values=row
            )

    def update_request_status(self):
        selected = self.admin_request_tree.selection()
        status = self.request_status.get()

        if not selected or not status:
            messagebox.showwarning(
                "Faltan datos",
                "Selecciona una solicitud y un estado."
            )
            return

        values = self.admin_request_tree.item(
            selected[0],
            "values"
        )

        request_id = values[0]

        with self.db.connect() as con:
            con.execute(
                """
                UPDATE SolicitudTramite
                SET estado=?
                WHERE id_solicitud=?
                """,
                (status, request_id)
            )

        self.refresh_admin_requests()
        self.request_status.set("")

        messagebox.showinfo(
            "Actualización",
            "El estado de la solicitud fue actualizado."
        )

    # ------------------------------------------------------
    # FUNCIONES DEL ADMINISTRADOR
    # ------------------------------------------------------

    def build_admin_tabs(self):

        self.build_admin_requests_tab()

        # Pestaña de usuarios
        frame = self.add_tab("Usuarios")

        ttk.Label(
            frame,
            text="Usuarios registrados",
            style="Section.TLabel"
        ).pack(anchor="w")

        self.user_tree = self.make_tree(
            frame,
            ("id", "nombre", "correo", "rol", "estado"),
            ("ID", "Nombre", "Correo", "Rol", "Estado")
        )

        self.refresh_users()

        form = ttk.LabelFrame(
            frame,
            text="Registrar usuario",
            padding=12
        )

        form.pack(fill="x", pady=10)

        self.new_name = ttk.Entry(form, width=22)
        self.new_email = ttk.Entry(form, width=25)
        self.new_password = ttk.Entry(
            form,
            width=18,
            show="*"
        )

        self.new_role = ttk.Combobox(
            form,
            state="readonly",
            width=18,
            values=(
                "Estudiante",
                "Docente",
                "Administrativo",
                "Administrador"
            )
        )

        self.new_career = ttk.Entry(form, width=22)
        self.new_semester = ttk.Entry(form, width=7)

        fields = [
            ("Nombre", self.new_name),
            ("Correo", self.new_email),
            ("Contraseña", self.new_password),
            ("Rol", self.new_role),
            ("Carrera (estudiante)", self.new_career),
            ("Semestre", self.new_semester)
        ]

        for idx, (label, widget) in enumerate(fields):
            ttk.Label(
                form,
                text=label
            ).grid(
                row=idx // 3 * 2,
                column=idx % 3,
                sticky="w",
                padx=5
            )

            widget.grid(
                row=idx // 3 * 2 + 1,
                column=idx % 3,
                sticky="ew",
                padx=5,
                pady=(0, 6)
            )

        ttk.Button(
            form,
            text="Crear usuario",
            style="Gold.TButton",
            command=self.create_user
        ).grid(
            row=4,
            column=2,
            sticky="e",
            padx=5,
            pady=5
        )

        # Pestaña de materias
        frame = self.add_tab("Materias")

        ttk.Label(
            frame,
            text="Materias registradas",
            style="Section.TLabel"
        ).pack(anchor="w")

        self.subject_tree = self.make_tree(
            frame,
            ("id", "nombre", "creditos", "docente"),
            ("ID", "Materia", "Créditos", "Docente")
        )

        self.refresh_subjects()

        form = ttk.LabelFrame(
            frame,
            text="Registrar materia",
            padding=12
        )

        form.pack(fill="x", pady=10)

        self.subject_name = ttk.Entry(
            form,
            width=30
        )

        self.subject_credits = ttk.Entry(
            form,
            width=10
        )

        self.subject_teacher = ttk.Combobox(
            form,
            state="readonly",
            width=35
        )

        ttk.Label(
            form,
            text="Nombre:"
        ).grid(
            row=0,
            column=0,
            sticky="w"
        )

        self.subject_name.grid(
            row=0,
            column=1,
            padx=6
        )

        ttk.Label(
            form,
            text="Créditos:"
        ).grid(
            row=0,
            column=2,
            sticky="w"
        )

        self.subject_credits.grid(
            row=0,
            column=3,
            padx=6
        )

        ttk.Label(
            form,
            text="Docente:"
        ).grid(
            row=1,
            column=0,
            sticky="w",
            pady=8
        )

        self.subject_teacher.grid(
            row=1,
            column=1,
            columnspan=2,
            sticky="ew",
            padx=6
        )

        ttk.Button(
            form,
            text="Agregar materia",
            style="Gold.TButton",
            command=self.create_subject
        ).grid(
            row=1,
            column=3,
            padx=6
        )

        self.teacher_choices = {}
        self.refresh_teacher_choices()

        # Pestaña de resumen
        frame = self.add_tab("Resumen")

        ttk.Label(
            frame,
            text="Resumen general del sistema",
            style="Section.TLabel"
        ).pack(anchor="w")

        ttk.Button(
            frame,
            text="Actualizar resumen",
            style="Gold.TButton",
            command=self.refresh_summary
        ).pack(anchor="w", pady=10)

        self.summary_text = tk.Text(
            frame,
            height=18,
            wrap="word",
            bg=WHITE,
            fg=TEXT,
            font=("Segoe UI", 10),
            relief="flat",
            padx=12,
            pady=12,
            highlightbackground=BORDER,
            highlightthickness=1
        )

        self.summary_text.pack(
            fill="both",
            expand=True
        )

        self.refresh_summary()

    # ------------------------------------------------------
    # CONSULTAR Y REGISTRAR USUARIOS
    # ------------------------------------------------------

    def refresh_users(self):
        self.clear_tree(self.user_tree)

        with self.db.connect() as con:
            rows = con.execute(
                """
                SELECT id_usuario,nombre,correo,rol,estado
                FROM Usuario
                ORDER BY id_usuario
                """
            ).fetchall()

        for row in rows:
            self.user_tree.insert(
                "",
                "end",
                values=row
            )

    def create_user(self):
        name = self.new_name.get().strip()
        email = self.new_email.get().strip().lower()
        password = self.new_password.get()
        role = self.new_role.get()
        career = self.new_career.get().strip()
        semester = self.new_semester.get().strip()

        if not name or not email or not password or not role:
            messagebox.showwarning(
                "Validación",
                "Nombre, correo, contraseña y rol son obligatorios."
            )
            return

        if "@" not in email or "." not in email.split("@")[-1]:
            messagebox.showwarning(
                "Validación",
                "Escribe un correo válido."
            )
            return

        if role == "Estudiante":
            if not career or not semester.isdigit() or int(semester) < 1:
                messagebox.showwarning(
                    "Validación",
                    "Para estudiantes indica carrera y semestre válido."
                )
                return

        try:
            with self.db.connect() as con:
                cur = con.cursor()

                cur.execute(
                    """
                    INSERT INTO Usuario(
                        nombre,correo,password_hash,rol,estado
                    )
                    VALUES(?,?,?,?,?)
                    """,
                    (
                        name,
                        email,
                        hash_password(password),
                        role,
                        "Activo"
                    )
                )

                user_id = cur.lastrowid

                if role == "Estudiante":
                    matricula = "A" + str(user_id).zfill(3)

                    cur.execute(
                        """
                        INSERT INTO Estudiante(
                            matricula,id_usuario,carrera,semestre
                        )
                        VALUES(?,?,?,?)
                        """,
                        (
                            matricula,
                            user_id,
                            career,
                            int(semester)
                        )
                    )

                elif role == "Docente":
                    cur.execute(
                        """
                        INSERT INTO Docente(
                            id_usuario,numero_empleado,
                            especialidad,departamento
                        )
                        VALUES(?,?,?,?)
                        """,
                        (
                            user_id,
                            "D" + str(user_id).zfill(3),
                            "General",
                            "Académico"
                        )
                    )

            self.refresh_users()

            for widget in (
                self.new_name,
                self.new_email,
                self.new_password,
                self.new_career,
                self.new_semester
            ):
                widget.delete(0, "end")

            self.new_role.set("")

            messagebox.showinfo(
                "Usuario creado",
                "El usuario se registró correctamente."
            )

        except sqlite3.IntegrityError:
            messagebox.showerror(
                "Registro duplicado",
                "El correo ya existe o hay datos duplicados."
            )

        except sqlite3.Error as exc:
            messagebox.showerror(
                "Error",
                f"No se pudo crear el usuario:\n{exc}"
            )

    # ------------------------------------------------------
    # CONSULTAR Y REGISTRAR MATERIAS
    # ------------------------------------------------------

    def refresh_subjects(self):
        self.clear_tree(self.subject_tree)

        with self.db.connect() as con:
            rows = con.execute(
                """
                SELECT m.id_materia,m.nombre,m.creditos,
                       COALESCE(u.nombre,'Sin asignar')
                FROM Materia m
                LEFT JOIN Docente d ON d.id_docente=m.id_docente
                LEFT JOIN Usuario u ON u.id_usuario=d.id_usuario
                ORDER BY m.nombre
                """
            ).fetchall()

        for row in rows:
            self.subject_tree.insert(
                "",
                "end",
                values=row
            )

    def refresh_teacher_choices(self):
        with self.db.connect() as con:
            rows = con.execute(
                """
                SELECT d.id_docente,u.nombre
                FROM Docente d
                JOIN Usuario u ON u.id_usuario=d.id_usuario
                ORDER BY u.nombre
                """
            ).fetchall()

        self.teacher_choices = {
            f"{name} (ID {teacher_id})": teacher_id
            for teacher_id, name in rows
        }

        self.subject_teacher["values"] = list(
            self.teacher_choices.keys()
        )

    def create_subject(self):
        name = self.subject_name.get().strip()
        credits_raw = self.subject_credits.get().strip()
        teacher_label = self.subject_teacher.get()

        if not name or not credits_raw:
            messagebox.showwarning(
                "Validación",
                "El nombre y los créditos son obligatorios."
            )
            return

        if not credits_raw.isdigit() or not 1 <= int(credits_raw) <= 20:
            messagebox.showwarning(
                "Validación",
                "Los créditos deben ser un número entre 1 y 20."
            )
            return

        teacher_id = (
            self.teacher_choices.get(teacher_label)
            if teacher_label else None
        )

        try:
            with self.db.connect() as con:
                con.execute(
                    """
                    INSERT INTO Materia(nombre,creditos,id_docente)
                    VALUES(?,?,?)
                    """,
                    (name, int(credits_raw), teacher_id)
                )

            self.subject_name.delete(0, "end")
            self.subject_credits.delete(0, "end")
            self.subject_teacher.set("")

            self.refresh_subjects()

            messagebox.showinfo(
                "Correcto",
                "La materia fue registrada."
            )

        except sqlite3.Error as exc:
            messagebox.showerror(
                "Error",
                f"No se pudo registrar la materia:\n{exc}"
            )

    # ------------------------------------------------------
    # RESUMEN GENERAL DEL SISTEMA
    # ------------------------------------------------------

    def refresh_summary(self):
        with self.db.connect() as con:
            counts = {
                "Usuarios": con.execute(
                    "SELECT COUNT(*) FROM Usuario"
                ).fetchone()[0],

                "Estudiantes": con.execute(
                    "SELECT COUNT(*) FROM Estudiante"
                ).fetchone()[0],

                "Docentes": con.execute(
                    "SELECT COUNT(*) FROM Docente"
                ).fetchone()[0],

                "Materias": con.execute(
                    "SELECT COUNT(*) FROM Materia"
                ).fetchone()[0],

                "Inscripciones": con.execute(
                    "SELECT COUNT(*) FROM Inscripcion"
                ).fetchone()[0],

                "Calificaciones": con.execute(
                    "SELECT COUNT(*) FROM Calificacion"
                ).fetchone()[0],

                "Solicitudes": con.execute(
                    "SELECT COUNT(*) FROM SolicitudTramite"
                ).fetchone()[0],

                "Adeudos pendientes": con.execute(
                    """
                    SELECT COUNT(*)
                    FROM Adeudo
                    WHERE estado='Pendiente'
                    """
                ).fetchone()[0]
            }

        self.summary_text.delete("1.0", "end")

        self.summary_text.insert(
            "end",
            "INDICADORES GENERALES\n\n"
        )

        for label, count in counts.items():
            self.summary_text.insert(
                "end",
                f"{label}: {count}\n"
            )

    # ------------------------------------------------------
    # UTILIDAD PARA LIMPIAR TABLAS
    # ------------------------------------------------------

    @staticmethod
    def clear_tree(tree):
        for item in tree.get_children():
            tree.delete(item)


# ==========================================================
# EJECUCIÓN DEL PROGRAMA
# ==========================================================

def main():
    root = tk.Tk()
    UniversityApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
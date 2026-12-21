from flask import Blueprint, render_template, request, flash, redirect, url_for, session, jsonify
from flask_login import login_user, logout_user, login_required, current_user
from flask_wtf.csrf import generate_csrf
from models import User
from werkzeug.security import check_password_hash

auth_bp = Blueprint('auth_bp', __name__)

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        
        # Consultamos el usuario
        user = User.query.filter_by(email=email).first()
        
        # Validar contraseña cifrada
        if user and check_password_hash(user.password_hash, password):
            session.permanent = True
            login_user(user, remember=True) # Sesión persistente en navegador y PWA
            flash('¡Sesión iniciada con éxito!', 'success')
            
            # Redirección inteligente basada en ROL o hacia la raíz para delegar el control
            return redirect(url_for('index'))
        
        flash('Tus credenciales (Correo o Contraseña) son inválidas.', 'error')
        return redirect(url_for('auth_bp.login'))
        
    # GET: Mostrar Formulario normal
    return render_template('auth/login.html')

@auth_bp.route('/logout')
@login_required
def logout():
    logout_user() # Rompe la sesión
    flash('¡Has cerrado tu sesión de manera segura!', 'success')
    return redirect(url_for('auth_bp.login'))

@auth_bp.route('/ping', methods=['GET'])
def ping():
    """Keep-alive de sesión y renovación de token CSRF para tablets/PWA."""
    if not current_user.is_authenticated:
        return jsonify({'authenticated': False}), 401
    session.permanent = True
    return jsonify({'authenticated': True, 'csrf_token': generate_csrf()})

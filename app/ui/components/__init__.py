"""Componentes independentes da interface. Nenhum conhece IA, voz ou banco de dados."""

from .chat_view import ChatView, MessageRole
from .confirmation_bar import ConfirmationBar
from .header import Header
from .input_bar import InputBar
from .avatar_view import AvatarView
from .orb import JarvisOrb
from .robot_eye import RobotEye
from .status_bar import StatusBar

__all__ = ["AvatarView", "RobotEye", "ChatView", "ConfirmationBar", "Header", "InputBar", "JarvisOrb", "MessageRole", "StatusBar"]

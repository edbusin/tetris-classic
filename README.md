# 🧱 Tetris Classic

Jogo clássico do Tetris feito em Python com Pygame.

## Como jogar

```bash
pip install pygame
python tetris.py
```

## Controles

| Tecla | Ação |
|-------|------|
| ⬅ ➡ | Mover para os lados |
| ⬇ | Acelerar descida |
| ⬆ | Rotacionar peça |
| ESPAÇO | Hard drop (queda instantânea) |
| P | Pausar/Continuar |
| R | Reiniciar (após Game Over) |
| ESC | Sair |

## Funcionalidades

- 7 Tetriminos clássicos (I, O, T, S, Z, J, L) com cores distintas
- Grid 10×20 com ghost piece (sombra)
- Wall kick nas rotações
- 7-bag randomizer (distribuição justa)
- Sistema de pontuação: 1 linha = 100pts, 4 linhas (Tetris) = 800pts
- Níveis progressivos com aumento de velocidade
- High score persistente (highscore.txt)
- Tela de título, pausa e game over
- Animação de flash ao limpar linhas

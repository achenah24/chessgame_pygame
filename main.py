import pygame
import sys

pygame.init()

# Constants
WIDTH, HEIGHT = 600, 600
SQUARE_SIZE = WIDTH // 8

# colors
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
BROWN = (139, 69, 19)
YELLOW = (255, 255, 0)
GREEN = (0, 255, 0)
ORANGE = (255, 165, 0)
RED = (255, 0, 0)

# create the screen
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Chess Game")


# Chess piece class
class ChessPiece:
    def __init__(self, color, type, image):
        self.color = color
        self.type = type
        self.image = pygame.image.load(image)
        self.image = pygame.transform.scale(self.image, (SQUARE_SIZE, SQUARE_SIZE))
        self.has_moved = False


# Helper for queen promotion image
def get_queen_image(color: str) -> str:
    # Match your existing file names
    return 'images/Chess_qlt60.png' if color == 'white' else 'images/Chess_qdt60.png'


# Initialize the board
board = [[None for _ in range(8)] for _ in range(8)]

# Current Player
current_player = 'white'

# selected piece
selected_piece = None
selected_pos = None

# en passant target square (row, col) where a pawn can capture en passant
en_passant_target = None

# legal moves for currently selected piece
legal_moves = []

# 'check', 'mate', 'stalemate' or None (used only for highlight)
king_status = None


def init_board():
    # Pawns
    for col in range(8):
        board[1][col] = ChessPiece('black', 'pawn', 'images/Chess_pdt60.png')
        board[6][col] = ChessPiece('white', 'pawn', 'images/Chess_plt60.png')
    # Rooks
    board[0][0] = board[0][7] = ChessPiece('black', 'rook', 'images/Chess_rdt60.png')
    board[7][0] = board[7][7] = ChessPiece('white', 'rook', 'images/Chess_rlt60.png')
    # Knights
    board[0][1] = board[0][6] = ChessPiece('black', 'knight', 'images/Chess_ndt60.png')
    board[7][1] = board[7][6] = ChessPiece('white', 'knight', 'images/Chess_nlt60.png')
    # Bishops
    board[0][2] = board[0][5] = ChessPiece('black', 'bishop', 'images/Chess_bdt60.png')
    board[7][2] = board[7][5] = ChessPiece('white', 'bishop', 'images/Chess_blt60.png')
    # Queens
    board[0][3] = ChessPiece('black', 'queen', 'images/Chess_qdt60.png')
    board[7][3] = ChessPiece('white', 'queen', 'images/Chess_qlt60.png')
    # Kings
    board[0][4] = ChessPiece('black', 'king', 'images/Chess_kdt60.png')
    board[7][4] = ChessPiece('white', 'king', 'images/Chess_klt60.png')


# Function to draw the board
def draw_board():
    # base squares
    for row in range(8):
        for col in range(8):
            color = WHITE if (row + col) % 2 == 0 else BROWN
            pygame.draw.rect(screen, color, (col * SQUARE_SIZE, row * SQUARE_SIZE,
                                             SQUARE_SIZE, SQUARE_SIZE))

    # selected square
    if selected_pos:
        pygame.draw.rect(screen, YELLOW,
                         (selected_pos[1] * SQUARE_SIZE, selected_pos[0] * SQUARE_SIZE,
                          SQUARE_SIZE, SQUARE_SIZE), 3)

    # legal move dots
    for (r, c) in legal_moves:
        center = (c * SQUARE_SIZE + SQUARE_SIZE // 2,
                  r * SQUARE_SIZE + SQUARE_SIZE // 2)
        pygame.draw.circle(screen, GREEN, center, SQUARE_SIZE // 6)

    # king highlight (check / checkmate)
    if king_status in ("check", "mate"):
        king_pos = None
        for r in range(8):
            for c in range(8):
                piece = board[r][c]
                if piece and piece.color == current_player and piece.type == 'king':
                    king_pos = (r, c)
                    break
            if king_pos:
                break

        if king_pos:
            kr, kc = king_pos
            color = ORANGE if king_status == "check" else RED
            pygame.draw.rect(screen, color,
                             (kc * SQUARE_SIZE, kr * SQUARE_SIZE,
                              SQUARE_SIZE, SQUARE_SIZE), 4)


# Function to draw the pieces
def draw_piece():
    for row in range(8):
        for col in range(8):
            piece = board[row][col]
            if piece:
                screen.blit(piece.image, (col * SQUARE_SIZE, row * SQUARE_SIZE))


# Function to get pseudo-legal moves for a piece
def get_valid_moves(piece, row, col, attacks_only=False):
    """
    attacks_only = True : on veut juste les cases attaquées (pour is_check / is_square_attacked)
    attacks_only = False : vrais coups possibles (avec roque, en passant, etc.)
    """
    moves = []
    global en_passant_target

    if piece.type == 'pawn':
        direction = -1 if piece.color == 'white' else 1

        # Forward moves (only when not attacks_only)
        if not attacks_only:
            if 0 <= row + direction < 8 and board[row + direction][col] is None:
                moves.append((row + direction, col))
                # Double step from starting rank
                if (piece.color == 'white' and row == 6) or (piece.color == 'black' and row == 1):
                    if board[row + 2 * direction][col] is None:
                        moves.append((row + 2 * direction, col))

        # Captures & en passant
        for dc in [-1, 1]:
            r = row + direction
            c = col + dc
            if 0 <= r < 8 and 0 <= c < 8:
                if attacks_only:
                    # Pawns attack diagonally regardless of occupancy
                    moves.append((r, c))
                else:
                    # Normal capture
                    if board[r][c] and board[r][c].color != piece.color:
                        moves.append((r, c))
                    # En passant capture
                    elif en_passant_target == (r, c):
                        behind_row = row
                        behind_col = c
                        captured = board[behind_row][behind_col]
                        if captured and captured.color != piece.color and captured.type == 'pawn':
                            moves.append((r, c))

    elif piece.type == 'rook':
        for dr, dc in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
            r, c = row + dr, col + dc
            while 0 <= r < 8 and 0 <= c < 8:
                if board[r][c] is None:
                    moves.append((r, c))
                elif board[r][c].color != piece.color:
                    moves.append((r, c))
                    break
                else:
                    break
                r, c = r + dr, c + dc

    elif piece.type == 'knight':
        for dr, dc in [(2, 1), (2, -1), (-2, 1), (-2, -1),
                       (1, 2), (1, -2), (-1, 2), (-1, -2)]:
            r, c = row + dr, col + dc
            if 0 <= r < 8 and 0 <= c < 8 and (board[r][c] is None or board[r][c].color != piece.color):
                moves.append((r, c))

    elif piece.type == 'bishop':
        for dr, dc in [(1, 1), (1, -1), (-1, 1), (-1, -1)]:
            r, c = row + dr, col + dc
            while 0 <= r < 8 and 0 <= c < 8:
                if board[r][c] is None:
                    moves.append((r, c))
                elif board[r][c].color != piece.color:
                    moves.append((r, c))
                    break
                else:
                    break
                r, c = r + dr, c + dc

    elif piece.type == 'queen':
        for dr, dc in [(1, 0), (-1, 0), (0, 1), (0, -1),
                       (1, 1), (1, -1), (-1, 1), (-1, -1)]:
            r, c = row + dr, col + dc
            while 0 <= r < 8 and 0 <= c < 8:
                if board[r][c] is None:
                    moves.append((r, c))
                elif board[r][c].color != piece.color:
                    moves.append((r, c))
                    break
                else:
                    break
                r, c = r + dr, c + dc

    elif piece.type == 'king':
        # Normal king moves
        for dr in [-1, 0, 1]:
            for dc in [-1, 0, 1]:
                if dr == 0 and dc == 0:
                    continue
                r, c = row + dr, col + dc
                if 0 <= r < 8 and 0 <= c < 8 and (board[r][c] is None or board[r][c].color != piece.color):
                    moves.append((r, c))

        # Castling (only for real moves, not for attacks)
        if not attacks_only and not piece.has_moved:
            enemy = 'black' if piece.color == 'white' else 'white'

            # King must not be in check
            if not is_square_attacked(row, col, enemy):
                # Short castle (king side): king to col 6
                if board[row][5] is None and board[row][6] is None:
                    rook = board[row][7]
                    if rook and rook.type == 'rook' and not rook.has_moved:
                        if not is_square_attacked(row, 5, enemy) and not is_square_attacked(row, 6, enemy):
                            moves.append((row, 6))

                # Long castle (queen side): king to col 2
                if board[row][1] is None and board[row][2] is None and board[row][3] is None:
                    rook = board[row][0]
                    if rook and rook.type == 'rook' and not rook.has_moved:
                        if not is_square_attacked(row, 3, enemy) and not is_square_attacked(row, 2, enemy):
                            moves.append((row, 2))

    return moves


def is_square_attacked(row, col, by_color):
    """Return True if square (row, col) is attacked by color by_color."""
    for r in range(8):
        for c in range(8):
            piece = board[r][c]
            if piece and piece.color == by_color:
                if (row, col) in get_valid_moves(piece, r, c, attacks_only=True):
                    return True
    return False


# Function to check if the king is in check
def is_check(color):
    king_pos = None

    # Find the king
    for r in range(8):
        for c in range(8):
            piece = board[r][c]
            if piece and piece.color == color and piece.type == 'king':
                king_pos = (r, c)
                break
        if king_pos:
            break

    if king_pos is None:
        # Should not happen in normal chess, but just in case
        return False

    enemy = 'white' if color == 'black' else 'black'
    return is_square_attacked(king_pos[0], king_pos[1], enemy)


# function to check for checkmate / stalemate
def is_game_over():
    global en_passant_target

    for r in range(8):
        for c in range(8):
            piece = board[r][c]
            if piece and piece.color == current_player:
                valid_moves = get_valid_moves(piece, r, c)
                for move in valid_moves:
                    mr, mc = move

                    temp = board[mr][mc]
                    captured_en_passant = None
                    captured_en_passant_pos = None

                    # En passant simulation
                    if piece.type == 'pawn' and en_passant_target == (mr, mc) and temp is None:
                        captured_en_passant_pos = (r, mc)
                        captured_en_passant = board[captured_en_passant_pos[0]][captured_en_passant_pos[1]]
                        board[captured_en_passant_pos[0]][captured_en_passant_pos[1]] = None

                    # Make the move
                    board[mr][mc] = piece
                    board[r][c] = None

                    check = is_check(current_player)

                    # Undo the move
                    board[r][c] = piece
                    board[mr][mc] = temp
                    if captured_en_passant_pos is not None:
                        board[captured_en_passant_pos[0]][captured_en_passant_pos[1]] = captured_en_passant

                    if not check:
                        return False
    return True


def generate_legal_moves_for_piece(piece, row, col):
    """Return only moves that do NOT leave own king in check."""
    legal = []
    global en_passant_target

    valid_moves = get_valid_moves(piece, row, col)
    for (mr, mc) in valid_moves:
        temp = board[mr][mc]
        captured_en_passant = None
        captured_en_passant_pos = None

        # En passant simulation
        if piece.type == 'pawn' and en_passant_target == (mr, mc) and temp is None:
            captured_en_passant_pos = (row, mc)
            captured_en_passant = board[captured_en_passant_pos[0]][captured_en_passant_pos[1]]
            board[captured_en_passant_pos[0]][captured_en_passant_pos[1]] = None

        # simulate move
        board[mr][mc] = piece
        board[row][col] = None

        if not is_check(piece.color):
            legal.append((mr, mc))

        # undo
        board[row][col] = piece
        board[mr][mc] = temp
        if captured_en_passant_pos is not None:
            board[captured_en_passant_pos[0]][captured_en_passant_pos[1]] = captured_en_passant

    return legal


# Function to handle mouse clicks
def handle_click(pos):
    global selected_piece, selected_pos, current_player, en_passant_target, legal_moves

    col = pos[0] // SQUARE_SIZE
    row = pos[1] // SQUARE_SIZE

    # No piece selected yet
    if selected_piece is None:
        piece = board[row][col]
        if piece and piece.color == current_player:
            selected_piece = piece
            selected_pos = (row, col)
            legal_moves = generate_legal_moves_for_piece(piece, row, col)
        else:
            selected_piece = None
            selected_pos = None
            legal_moves = []
        return

    # A piece is already selected
    start_row, start_col = selected_pos
    dest_row, dest_col = row, col

    # Click on same square = deselect
    if dest_row == start_row and dest_col == start_col:
        selected_piece = None
        selected_pos = None
        legal_moves = []
        return

    # Click on another own piece = change selection
    clicked_piece = board[row][col]
    if clicked_piece and clicked_piece.color == current_player and (row, col) not in legal_moves:
        selected_piece = clicked_piece
        selected_pos = (row, col)
        legal_moves = generate_legal_moves_for_piece(clicked_piece, row, col)
        return

    # If click is a legal move, execute it
    if (dest_row, dest_col) in legal_moves:
        piece = selected_piece

        # EN PASSANT capture
        if piece.type == 'pawn' and en_passant_target == (dest_row, dest_col) and board[dest_row][dest_col] is None:
            board[start_row][dest_col] = None  # captured pawn

        # Move the piece
        board[start_row][start_col] = None
        board[dest_row][dest_col] = piece

        # Castling: king moved 2 squares horizontally
        if piece.type == 'king' and abs(dest_col - start_col) == 2:
            if dest_col == 6:  # short castle
                rook_start_col = 7
                rook_end_col = 5
            else:              # long castle
                rook_start_col = 0
                rook_end_col = 3

            rook = board[start_row][rook_start_col]
            board[start_row][rook_start_col] = None
            board[start_row][rook_end_col] = rook
            if rook:
                rook.has_moved = True

        piece.has_moved = True

        # Reset en passant target
        en_passant_target = None
        # If pawn moved two squares, set new en passant target
        if piece.type == 'pawn' and abs(dest_row - start_row) == 2:
            mid_row = (start_row + dest_row) // 2
            en_passant_target = (mid_row, dest_col)

        # Pawn promotion
        if piece.type == 'pawn' and (dest_row == 0 or dest_row == 7):
            board[dest_row][dest_col] = ChessPiece(
                piece.color, 'queen', get_queen_image(piece.color)
            )

        # Switch turns
        current_player = 'black' if current_player == 'white' else 'white'

        # Optional: print result in console
        if is_game_over():
            if is_check(current_player):
                print(f"Checkmate! {current_player.capitalize()} loses.")
            else:
                print("Stalemate!")

    # Clear selection after click (move or not)
    selected_piece = None
    selected_pos = None
    legal_moves = []


# Main game loop
def main():
    init_board()
    global king_status

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            elif event.type == pygame.MOUSEBUTTONDOWN:
                handle_click(pygame.mouse.get_pos())

        # Update king_status for highlight
        in_check = is_check(current_player)
        no_moves = is_game_over()
        if in_check and no_moves:
            king_status = "mate"
        elif in_check:
            king_status = "check"
        elif no_moves:
            king_status = "stalemate"
        else:
            king_status = None

        draw_board()
        draw_piece()
        pygame.display.flip()


if __name__ == "__main__":
    main()

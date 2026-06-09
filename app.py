from flask import Flask, render_template
from flask_socketio import SocketIO, emit
import random
import string
from flask_socketio import SocketIO, emit, join_room
from flask import request
import chess





app = Flask(__name__)

socketio = SocketIO(
    app,
    cors_allowed_origins="*"
)

games = {}

def win(board, symbol):

    # Rows
    for row in range(3):

        if (
            board[row][0] == symbol and
            board[row][1] == symbol and
            board[row][2] == symbol
        ):

            return [
                (row, 0),
                (row, 1),
                (row, 2)
            ]

    # Columns
    for col in range(3):

        if (
            board[0][col] == symbol and
            board[1][col] == symbol and
            board[2][col] == symbol
        ):

            return [
                (0, col),
                (1, col),
                (2, col)
            ]

    # Main diagonal

    if (
        board[0][0] == symbol and
        board[1][1] == symbol and
        board[2][2] == symbol
    ):

        return [
            (0, 0),
            (1, 1),
            (2, 2)
        ]

    # Anti diagonal

    if (
        board[0][2] == symbol and
        board[1][1] == symbol and
        board[2][0] == symbol
    ):

        return [
            (0, 2),
            (1, 1),
            (2, 0)
        ]

    return None


def draw(board):

    for row in board:
        if '-' in row:
            return False

    return True

chess_games = {}





@app.route('/')
def home():
    return render_template('home.html')
@app.route('/ttt_multiplayer')
def ttt_multiplayer():
    return render_template('tictacktoemulti.html')

@app.route('/chess_multiplayer')
def chess_multiplayer():
    return render_template('chessmulti.html')
    

@socketio.on('hello')
def handle_hello(data):

    print("Received from client:", data)

    emit('server_message', {
        'message': 'Hello from Flask SocketIO Server!'
    })
@socketio.on('create_game')
def handle_create_game(data):

    room_code = ''.join(
        random.choices(
            string.ascii_uppercase + string.digits,
            k=6
        )
    )
    join_room(room_code)

    games[room_code] = {

    "player1": {
        "name": data["player_name"],
        "symbol": "X",
        "sid": request.sid
    },

    "player2": None,

    "board": [
        ['-','-','-'],
        ['-','-','-'],
        ['-','-','-']
    ],

    "current_turn": "X",
    "game_over": False,
    "rematch_requests": set()
    }

    print(games)

    emit('room_created', {
        'room_code': room_code
    })
@socketio.on('join_game')
def handle_join(data):

    room = data['room_code']
    name = data['player_name']


    if room not in games:

        emit('error', {
            'message': 'Room not found!'
        })

        return

    if games[room]['player2'] is not None:

        emit('error', {
            'message': 'Room is full!'
        })

        return

    games[room]['player2'] = {
    "name": name,
    "symbol": "O",
    "sid": request.sid
}

    print(games)
    join_room(room)

    emit(
        'game_started',
        {
            'player1': games[room]['player1'],
            'player2': games[room]['player2'],
            'room': room
        },
        room=room
    )

@socketio.on('make_move')
def handle_make_move(data):
    room=data['room']
    row=data['row']
    col=data['col']
    game=games[room]
    if game['game_over']:
        emit('error',{"message":"Game is over"},room=room)
        return
    if game['board'][row][col]!="-":
        emit('error',{"message":"Cell is already filled"},room=room)
        return
    sid = request.sid

    if game['current_turn'] == 'X':

        if sid != game["player1"]["sid"]:
            emit("error", {"message":"Wait for your turn"})
            return

    else:

        if sid != game["player2"]["sid"]:
            emit("error", {"message":"Wait for your turn"})
            return

    symbol = game['current_turn']
    game['board'][row][col] = symbol
    winning_cells = win(game['board'],symbol)
    
    if winning_cells:
        game["game_over"] = True
        if symbol == 'X':
            winner = game['player1']['name']
        else:
            winner = game['player2']['name']

        emit(
            "game_over",
            {
                "winner": winner,
                "board": game["board"],
                "winning_cells": winning_cells
            },
            room=room
        )

        return
    if draw(game['board']):

        game["game_over"] = True

        emit(
            "draw",
            {
                "board": game["board"]
            },
        room=room
    )

        return
    if symbol == 'X':
        game['current_turn']='O'
    else:
        game['current_turn']='X'
    emit('board_updated',{"board":game['board'],"current_turn":game['current_turn']},room=room)
    
@socketio.on('disconnect')
def handle_disconnect():

    sid = request.sid

    for room, game in games.items():

        if game["player1"]["sid"] == sid:

            emit(
                "opponent_left",
                {
                    "message": f"{game['player1']['name']} disconnected"
                },
                room=room
            )

            return

        if game["player2"] and game["player2"]["sid"] == sid:

            emit(
                "opponent_left",
                {
                    "message": f"{game['player2']['name']} disconnected"
                },
                room=room
            )

            return
@socketio.on("rematch_request")
def handle_rematch(data):

    room = data["room"]

    game = games[room]

    game["rematch_requests"].add(request.sid)

    if len(game["rematch_requests"]) == 2:

        game["board"] = [
            ['-','-','-'],
            ['-','-','-'],
            ['-','-','-']
        ]

        game["game_over"] = False
        game["current_turn"] = "X"
        game["rematch_votes"] = 0
        game["rematch_requests"].clear()

        emit(
            "rematch_started",
            {
                "board": game["board"],
                "current_turn": "X"
            },
            room=room
        )
@socketio.on("chat_message")
def handle_chat(data):

    room = data["room"]

    emit(
        "chat_message",
        {
            "player": data["player"],
            "message": data["message"]
        },
        room=room
    )



#chessn start

@socketio.on('create_chess_game')
def create_chess_game(data):

    room_code = ''.join(
        random.choices(
            string.ascii_uppercase + string.digits,
            k=6
        )
    )

    join_room(room_code)

    chess_games[room_code] = {

        "player1": {
            "name": data["player_name"],
            "color": "white",
            "sid": request.sid
        },

        "player2": None,

        "board": chess.Board(),

        "game_over": False,
        "rematch_requests": set(),
        "moves": [],
        "captured_white": [],
        "captured_black": []
    }

    emit(
        "chess_room_created",
        {
            "room_code": room_code
        }
    )
@socketio.on('join_chess_game')
def join_chess_game(data):

    room = data["room_code"]

    if room not in chess_games:

        emit(
            "error",
            {
                "message": "Room not found"
            }
        )

        return

    chess_games[room]["player2"] = {

        "name": data["player_name"],
        "color": "black",
        "sid": request.sid
    }

    join_room(room)

    emit(
    "chess_started",
    {
        "player1": chess_games[room]["player1"],
        "player2": chess_games[room]["player2"],
        "room": room,
        "fen": chess_games[room]["board"].board_fen()
    },
    room=room
    )

@socketio.on("make_chess_move")
def make_chess_move(data):

    room = data["room"]

    game = chess_games[room]

    if game["game_over"]:

        emit(
            "error",
            {
                "message": "Game is over"
            }
        )

        return

    sid = request.sid

    # ==========================
    # TURN VALIDATION
    # ==========================

    if game["board"].turn == chess.WHITE:

        if sid != game["player1"]["sid"]:

            emit(
                "error",
                {
                    "message": "White's turn"
                }
            )

            return

    else:

        if sid != game["player2"]["sid"]:

            emit(
                "error",
                {
                    "message": "Black's turn"
                }
            )

            return

    from_square = data["from"]
    to_square = data["to"]
    promotion = data.get("promotion")
    # ==========================
    # PIECE VALIDATION
    # ==========================

    piece = game["board"].piece_at(
        chess.parse_square(from_square)
    )

    if piece is None:

        emit(
            "error",
            {
                "message": "No piece selected"
            }
        )

        return

    if game["board"].turn == chess.WHITE:

        if piece.color != chess.WHITE:

            emit(
                "error",
                {
                    "message": "Select your own piece"
                }
            )

            return

    else:

        if piece.color != chess.BLACK:

            emit(
                "error",
                {
                    "message": "Select your own piece"
                }
            )

            return

    # ==========================
    # MOVE VALIDATION
    # ==========================

    if promotion:

        move = chess.Move.from_uci(
        from_square +
        to_square +
        promotion.lower()
    )

    else:

        move = chess.Move.from_uci(
        from_square +
        to_square
    )

    if move not in game["board"].legal_moves:

        emit(
            "error",
            {
                "message": "Illegal move"
            }
        )

        return

    # ==========================
    # MAKE MOVE
    # ==========================
    captured_piece = None

    if game["board"].is_capture(move):

        captured_piece = game["board"].piece_at(
            move.to_square
        )

    game["board"].push(move)
    game["last_move"] = {
    "from": from_square,
    "to": to_square
}
    if captured_piece:

        if captured_piece.color == chess.WHITE:

            game["captured_white"].append(
                captured_piece.symbol()
            )

        else:

            game["captured_black"].append(
                captured_piece.symbol()
            )
    
    game["moves"].append(
    move.uci()
)
    emit(
    "move_history",
    {
        "moves": game["moves"]
    },
    room=room
    )
    

    # ==========================
    # CHECKMATE
    # ==========================

    if game["board"].is_checkmate():

        winner = (
            game["player1"]["name"]
            if game["board"].turn == chess.BLACK
            else game["player2"]["name"]
        )

        emit(
            "chess_game_over",
            {
                "winner": winner,
                "reason": "Checkmate"
            },
            room=room
        )

        game["game_over"] = True

        return

    # ==========================
    # STALEMATE
    # ==========================

    if game["board"].is_stalemate():

        game["game_over"] = True

        emit(
            "chess_draw",
            {
                "reason": "Stalemate"
            },
            room=room
        )

        return

    # ==========================
    # CHECK
    # ==========================

    check = game["board"].is_check()

    # ==========================
    # UPDATE BOARD
    # ==========================
    turn = (
    "White"
    if game["board"].turn == chess.WHITE
    else "Black"
)
    emit(
    "board_state",
    {
        "fen": game["board"].board_fen(),
        "turn": turn,
        "check": check,
        "last_move": game["last_move"],
        "captured_white": game["captured_white"],
        "captured_black": game["captured_black"]
    },
    room=room
)
@socketio.on("get_legal_moves")
def get_legal_moves(data):

    room = data["room"]

    game = chess_games[room]

    square = data["square"]

    piece_square = chess.parse_square(square)

    legal_moves = []

    for move in game["board"].legal_moves:

        if move.from_square == piece_square:

            legal_moves.append(
                chess.square_name(move.to_square)
            )

    emit(
        "legal_moves",
        {
            "moves": legal_moves
        }
    )

@socketio.on("chess_rematch_request")
def chess_rematch_request(data):

    room = data["room"]

    game = chess_games[room]

    game["rematch_requests"].add(
        request.sid
    )

    if len(
        game["rematch_requests"]
    ) == 2:

        game["board"] = chess.Board()
        game["moves"] = []
        game["captured_white"] = []
        game["captured_black"] = []
        game["game_over"] = False
        game["last_move"] = None

        game["rematch_requests"].clear()
        emit(
            "chess_rematch_started",
            {
                "fen":
                game["board"].board_fen()
            },
            room=room
        )
@socketio.on("chess_chat_message")
def chess_chat_message(data):

    emit(
        "chess_chat_message",
        {
            "player": data["player"],
            "message": data["message"]
        },
        room=data["room"]
    )
if __name__ == '__main__':
    socketio.run(app, debug=True)
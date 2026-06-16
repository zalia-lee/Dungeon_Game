"""
the Dungeon Explorer game logic
"""
from pydantic import BaseModel
from typing import Callable
from moves import Move
import time
from typing import Literal
import random
from effects import (Effect, RandomBlur, FadeIn, ColorText, FlashEffect, 
                     FlashEffectRed)


ITEMS = {
    "k": "key",
    "w": "short_sword",
    "s": "shield",
    "W": "long_sword"
    }

VILLAINS = {
    }


#CURRENT_FLOOR = [".", ",", "'"]

class Move(BaseModel):
    tile: str
    from_x: int
    from_y: int
    speed_x: int
    speed_y: int
    progress: int = 0
    complete: bool = False
    finished: Callable = None
    
# Teleporting
class Teleporter(BaseModel):
    x: int
    y: int
    target_x: int
    target_y: int 
    effect: type[Effect] | None = FlashEffect
    
# Fireballs
class Fireball(BaseModel):
    x: int
    y: int
    direction: str
    move: Move = None

class Skeleton(BaseModel):
    x: int
    y: int
    direction: str
    move: Move = None
    #effect: type[Effect]
    
class Giant(BaseModel):
    x: int
    y: int
    direction: str
    move: Move = None
    
# Multiple Levels
class Level(BaseModel):
    level: list[list[str]]
    teleporters: list[Teleporter] = []
    fireball: list[Fireball] = []
    skeleton: list[Skeleton] = []
    giant: list[Giant] = []
    current_floor: str
    
# classes are used to structure data
class DungeonGame(BaseModel):
    status: str = "running"
    x: int # x position
    y: int # y position
    moves: list[Move] = []
    coins: int = 0
    health: int = 3
    items: list[str] = []
    secret_is_open: bool = False
    last_damage_time: float = 0.0
    current_level: Level
    level_number: int = 0
    effects: list[Effect] = []
    
    
def move_player(game: DungeonGame, direction: str) -> None:
    """Things that happen when the player walks on stuff"""
    moved = False
    
    new_x = game.x
    new_y = game.y
    
    # Move player
    if direction == "right":
        move = Move(tile="player",
                from_x=new_x, from_y=new_y,
                speed_x = 2, speed_y = 0
                )
        new_x += 1
        
    elif direction == "left":
        move = Move(tile="player",
                from_x=new_x, from_y=new_y,
                speed_x = -2, speed_y = 0
                )
        new_x -= 1
        
    elif direction == "up":
        move = Move(tile="player",
                from_x=new_x, from_y=new_y,
                speed_x = 0, speed_y = -2
                )
        new_y -= 1  
        
    elif direction == "down":
        move = Move(tile="player",
                from_x=new_x, from_y=new_y,
                speed_x = 0, speed_y = 2
                )
        new_y += 1
    
    
    
    # Collect coins
    if game.current_level.level[new_y][new_x] == "$":
        game.current_level.level[new_y][new_x] = game.current_level.current_floor# game.current_level.level.current_floor 
        game.coins += 1
    
    # Add damage when trap is hit
    if game.current_level.level[new_y][new_x] == "t":
        game.current_level.level[new_y][new_x] = game.current_level.current_floor 
        damage = 1
        take_damage(game, damage) 
        
    # Collecting items
    if game.current_level.level[new_y][new_x] in ITEMS:
        game.items.append(ITEMS[game.current_level.level[new_y][new_x]])
        game.current_level.level[new_y][new_x] = game.current_level.current_floor
   
    # Chests
    if game.current_level.level[new_y][new_x] == "%":
        game.current_level.level[new_y][new_x] = game.current_level.current_floor 
        game.coins += 3
    
    # Opening doors with keys
    if "key" in game.items and game.current_level.level[new_y][new_x] == "c":  # check whether there is a door
        game.items.remove("key")     # key can be used once
        game.current_level.level[new_y][new_x] = "d" # replace the closed door by an open one
        game.secret_is_open = True
   
    # Healing potion
    if game.current_level.level[new_y][new_x] == "h":
        game.current_level.level[new_y][new_x] = game.current_level.current_floor 
        if game.health < 3:
            game.health += 1
        
    # Walk on floor and through doors
    #if game.current_level.level[new_y][new_x] == "." or game.current_level.level[new_y][new_x] == "d":
    if game.current_level.level[new_y][new_x] in (
    game.current_level.current_floor,
    "d"
    ):
        game.x = new_x
        game.y = new_y
        moved = True
        
    
    # Exit game when stairs are reached
    if game.current_level.level[new_y][new_x] == "x":
        game.level_number += 1
    if game.level_number < len(LEVELS):
        # move to next level
        game.current_level = LEVELS[game.level_number]
    else:
        # no more levels left
        game.status = "finished"
    
    # Secret door
    if game.x == 4 and game.y == 6:
        if game.secret_is_open == False:
            game.current_level.level[6][5] = "c"  # wall in row 4 column 3      
            
    check_teleporters(game)
    check_fireball(game)
    check_skeleton(game)
    check_giant(game)
    
    if moved:
        game.moves.append(move)
    


def new_pos(x, y, direction):
    if direction == "right":
        x += 1
    elif direction == "left":
        x -= 1
    elif direction == "up":
        y -= 1
    elif direction == "down":
        y += 1
    return x, y
  

def check_teleporters(game):
    for t in game.current_level.teleporters:
        if game.x == t.x and game.y == t.y:
            game.x = t.target_x
            game.y = t.target_y
            
            if t.effect:
                game.effects.append(
                    t.effect(
                        x=game.x,
                        y=game.y,
                        countdown=250
                    )
                )
            
def start_game():      
        # Create level
        return DungeonGame(
            x=9,
            y=1,
            current_level = LEVEL_ONE,
            )

def parse_level(level):
    return [list(row) for row in level]

def take_damage(game, damage):
    current_time = time.time()
    if current_time - game.last_damage_time < 0.5:
        return
    game.last_damage_time = current_time
    for i in range(damage):
        if "shield" in game.items:
            game.items.remove("shield")
        else:
            game.health -= 1
        if game.health <= 0:
            game.status = "game over"
        
def move_fireball(game, fireball):
    new_x, new_y = new_pos(fireball.x, fireball.y, fireball.direction)
    
    if game.current_level.level[new_y][new_x] in ".$ksh,wW%":  # flies over coins and items
        fire_x, fire_y = enemy_speed(fireball.direction)
        fireball.move = Move(tile="fireball",
            from_x=fireball.x, from_y=fireball.y,
            speed_x = fire_x, speed_y = fire_y)
        
        game.moves.append(fireball.move)
    
        fireball.x = new_x
        fireball.y = new_y
        
    elif fireball.direction == "right":
        fireball.direction = "left"
    elif fireball.direction == "left":
        fireball.direction = "right"
    elif fireball.direction == "up":
        fireball.direction = "down"
    elif fireball.direction == "down":
        fireball.direction = "up"
 

def update(game):
    for f in game.current_level.fireball:
        if f.move == None or f.move.complete:
            move_fireball(game, f) 
            check_fireball(game)
    for f in game.current_level.skeleton:
        if f.move == None or f.move.complete:
            move_skeleton(game, f) 
            check_skeleton(game)
    for f in game.current_level.giant:
        if f.move == None or f.move.complete:
            move_giant(game, f) 
            check_giant(game)
    update_effects(game)

def enemy_speed(direction):
    speed_x = 0
    speed_y = 0
    if direction == "right":
        speed_x = 1
    elif direction == "left":
        speed_x = -1
    elif direction == "up":
        speed_y = -1
    elif direction == "down":
        speed_y = 1
    
    return speed_x, speed_y

def check_fireball(game):
    for f in game.current_level.fireball:
       if f.x == game.x and f.y == game.y:
           damage = 1
           take_damage(game, damage)


def check_skeleton(game):  
    for skeleton in game.current_level.skeleton:
        if skeleton.x == game.x and skeleton.y == game.y:
            if "short_sword" in game.items:
                game.items.remove("short_sword")
                game.current_level.skeleton.remove(skeleton)
            else:
                take_damage(game, 1)
    

            
def check_giant(game):
    for giant in game.current_level.giant:
        if giant.x == game.x and giant.y == game.y:
            if "long_sword" in game.items:
                game.items.remove("long_sword")
                game.current_level.giant.remove(giant)
            else:
                take_damage(game, 1)
            break

def move_skeleton(game, skeleton):  # called by update!
    skeleton.direction = random.choice(["up", "down", "left", "right"])
    new_x, new_y = new_pos(skeleton.x, skeleton.y, skeleton.direction)
    
    if game.current_level.level[new_y][new_x] in ".$ksh,wW%":  # flies over coins and items
        skel_x, skel_y = enemy_speed(skeleton.direction)
        skeleton.move = Move(tile="skeleton",
            from_x=skeleton.x, from_y=skeleton.y,
            speed_x = skel_x, speed_y = skel_y)
        
        game.moves.append(skeleton.move)
    
        skeleton.x = new_x
        skeleton.y = new_y
        
    elif skeleton.direction == "right":
        skeleton.direction = "left"
    elif skeleton.direction == "left":
        skeleton.direction = "right"
    elif skeleton.direction == "up":
        skeleton.direction = "down"
    elif skeleton.direction == "down":
        skeleton.direction = "up"
        
def move_giant(game, giant):  # called by update!
    giant.direction = random.choice(["up", "down", "left", "right"])
    new_x, new_y = new_pos(giant.x, giant.y, giant.direction)
    
    if game.current_level.level[new_y][new_x] in ".$ksh,wW%":  # flies over coins and items
        giant_x, giant_y = enemy_speed(giant.direction)
        giant.move = Move(tile="giant",
            from_x=giant.x, from_y=giant.y,
            speed_x = giant_x, speed_y = giant_y)
        
        game.moves.append(giant.move)
    
        giant.x = new_x
        giant.y = new_y
        
    elif giant.direction == "right":
        giant.direction = "left"
    elif giant.direction == "left":
        giant.direction = "right"
    elif giant.direction == "up":
        giant.direction = "down"
    elif giant.direction == "down":
        giant.direction = "up"

def update_effects(game):
    new_effects = []

    # add a loop that decreases the countdown for all effects
    # and only collect those where it is greater than zero
    for effect in game.effects:
        effect.countdown -= 1
        if effect.countdown > 0:
            new_effects.append(effect)
            
    game.effects = new_effects
        
        
# Levels
LEVEL_ONE = Level(
    level = parse_level([
        #12345678901234567
        "#################", #0
        "#t$$t.....#t...x#", #1
        "#.....ts..#..####", #2
        "####.######..#%.#", #3
        "#f...#.t..#..#.t#", #4
        "#k...#....##.#.t#", #5
        "#.$..#.#.w#h....#", #6
        "##t###.#..#...###", #7
        "#..$$.ht$....$..#", #8
        "#################", #9
        ]),

teleporters=[
    Teleporter(x=1, y=2, target_x=6, target_y=5), # effect=FlashEffect, ColorFadeIn, etc
    ],

fireball=[
    Fireball(x=1, y=8, direction="right"),
    Fireball(x=12, y=8, direction="up")
    ],
skeleton = [
    Skeleton(x=14, y=1, direction="left")
    ],

current_floor = ".",    
    )

LEVEL_TWO = Level(
    level = parse_level([
        #01234567890123456
        "*****************", #0
        "*$,,,,,,,,,$,,,,*", #1
        "*,htt,***********", #2
        "*,,,,kc,,,,,,,,h*", #3
        "***********w,,tt*", #4
        "*$,,,,c,,,,$,,,,*", #5
        "*$,,tt***********", #6
        "*,,,,,*,*h*$*t*,*", #7
        "*xtt,,*k,,,W,,,%*", #8
        "*****************", #9
        ]), 

teleporters=[
    Teleporter(x=15, y=4, target_x=15, target_y=7),
    Teleporter(x=7, y=7, target_x=12, target_y=5),
    ],

fireball=[
    Fireball(x=5, y=3, direction="up"),
    Fireball(x=11, y=4, direction="right"),
    Fireball(x=7, y=8, direction = "right"),
    ],
giant = [
    Giant(x=1, y=5, direction="right")
    ], 

current_floor = ",",    
    )
  
LEVELS = [LEVEL_ONE, LEVEL_TWO] 
 

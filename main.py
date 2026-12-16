
import pygame
import random
from dataclasses import dataclass, field

seed = (random.random())
print(seed)

map_width = random.randrange(27,35) # this is tied to screen size so dungeon size doesn't randomise when pressing r, only when starting and stopping the program
map_height = random.randrange(27,35)

tile_scale = 16 # changes scale. I assume this is in px?

target_amount_room = 7 # 6+shop
min_room_size = 4
max_room_size = 7

bg_colour = (25, 25, 30)
# ROOM_COLOUR = (110, 110, 125) # obsolete as we have colours for each room now
grid_colour = (40, 40, 45)

# defining colours rq
room_colours = {
    "normal": (110, 110, 125),
    "start": (241, 0, 255),
    "shop": (255, 228, 0)
}


@dataclass
class Room:
    x: int
    y: int
    width: int
    height: int
    # further down in the code we use this to define rooms as "shop" or "start" or "secret" or "end" etc
    room_type: str = "normal" # default assumes it's a normal room unless told otherwise
    # this is for our MST
    connections: list = field(default_factory=list)

    def intersects(self, other, padding=3): # padding used for wiggle room so rooms don't generate right next to each other. Means we gotta increase max_attempts
        return not (
            self.x + self.width + padding <= other.x or
            other.x + other.width + padding <= self.x or
            self.y + self.height + padding <= other.y or
            other.y + other.height + padding <= self.y
        )



class Dungeon:
    # a Dungeon is a class consisting of width, height and a list of rooms (width height given parameters)
    # When add_room is called, adds room to list of rooms
    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.rooms = []
        self.hallways = set()

    def add_room(self, room):
        self.rooms.append(room)



class DungeonGenerator:

    def __init__(self, width, height):
        self.width = width
        self.height = height

    def get_room_center(self, room):
        center_x = room.x + room.width // 2
        center_y = room.y + room.height // 2

        return (center_x, center_y)

    def get_all_edges(self, rooms):

        edges = []

        for i in range(len(rooms)):

            for j in range(i + 1, len(rooms)):

                # distance between room 1 (for i in range(len(rooms))) and room next one (for j in range(i+1))
                distance = self.get_distance(rooms[i], rooms[j])
                
                edges.append((distance, i, j))

        return edges

    # Manhattan distance not Euclidean distance (travels across a grid rather than going diagonally)
    # our thing goes horizontally first the vertically
    def get_distance(self, room1, room2):

        x1, y1 = self.get_room_center(room1)
        x2, y2 = self.get_room_center(room2)

        return abs(x2 - x1) + abs(y2 - y1)

    # finding minimum spanning tree
    def generate_mst(self, rooms):

        edges = self.get_all_edges(rooms)

        # Sort connections by distance
        edges.sort()

        # Each room initially belongs to its own group
        parent = list(range(len(rooms)))

        # Find which group a room belongs to
        def find(room):

            if parent[room] != room:
                parent[room] = find(parent[room])

            return parent[room]

        # Combine two groups
        def union(room1, room2):

            root1 = find(room1)
            root2 = find(room2)

            if root1 != root2:
                parent[root2] = root1
                return True

            return False

        mst = []

        # connections shortest to longest
        for distance, room1, room2 in edges:

            if union(room1, room2):

                mst.append((room1, room2))

            # MST has n-1 connections/hallways where n is amount of rooms
            if len(mst) == len(rooms) - 1:
                break

        return mst

    def make_hallway(self, dungeon, room1, room2):

        x1, y1 = self.get_room_center(room1)
        x2, y2 = self.get_room_center(room2)

        # left and right
        for x in range(min(x1, x2), max(x1, x2) + 1):
            dungeon.hallways.add((x, y1))

        # up and down
        for y in range(min(y1, y2), max(y1, y2) + 1):
            dungeon.hallways.add((x2, y))

    # generates rooms in the dungeon
    def generate(self):
        dungeon = Dungeon(self.width, self.height)

        # generate start room
        # parameters for start room
        start_width = 5
        start_height = 5
        # want to make this generate in the middle third later, weighted towards top left
        # let's start by making it generate in the middle third
        start_xpos = random.randrange(((self.width - start_width) // 3),(2*(self.width - start_width) //3)+1) # randomly selected between first and second third of screen
        start_ypos = random.randrange(((self.height - start_height) // 3),(2*(self.height - start_height) //3)+1) # same logic but with height

        start_room = Room(start_xpos,start_ypos,start_width,start_height,"start")

        # No need to check for any intersections, as this is the first room that'll be added and with therefore have priority
        # Gets added to the list of rooms too (rooms lists)
        dungeon.add_room(start_room)


        # Now we wanna add a shop room
        # This one is somewhere along the edge of the map
        # Crypt shops are apparently always 5x7 and never 7x5 so we'll stick to that
        shop_width = 5
        shop_height = 7

        # Randomising which corner the shop generates in
        # need to change this, shouldn't need to stick to the exact corner, but needs to be connected to the rest of the map
        corner = random.choice(["tl","tr","bl","br"]) # need this to be weighted towards top left later
        if corner == "tl":
            shop_xpos = 1
            shop_ypos = 1
        elif corner == "tr":
            shop_xpos = (map_width - shop_width)-1
            shop_ypos = 1
        elif corner == "bl":
            shop_xpos = 1
            shop_ypos = (map_height - shop_height)-1
        elif corner == "br":
            shop_xpos = (map_width - shop_width)-1
            shop_ypos = (map_height - shop_height)-1

        

        shop_room = Room(shop_xpos, shop_ypos, shop_width, shop_height,"shop")

        # This shouldn't ever collide with the start room and is the second room to be generated, so hopefully don't need to run intersect check
        dungeon.add_room(shop_room)



        # generate other filler rooms

        attempts = 0
        max_attempts = 1000

        while (len(dungeon.rooms) < target_amount_room and attempts < max_attempts):
            attempts += 1

            room_width = random.randint(min_room_size, max_room_size)
            room_height = random.randint(min_room_size, max_room_size) # generating width and height independently as we don't want all our rooms to be squares

            x = random.randint(1, self.width - room_width - 1)
            y = random.randint(1, self.height - room_height - 1)

            new_room = Room(x, y, room_width, room_height)

            # Check for intersections
            overlaps = any(new_room.intersects(existing)
                for existing in dungeon.rooms)

            if not overlaps:
                dungeon.add_room(new_room)


        # call minimum spanning tree
        connections = self.generate_mst(dungeon.rooms)

        # make hallways for every MST connection
        for room1_index, room2_index in connections:

            room1 = dungeon.rooms[room1_index]
            room2 = dungeon.rooms[room2_index]

            self.make_hallway(dungeon, room1, room2)

            # keeping track of connected rooms
            room1.connections.append(room2_index)
            room2.connections.append(room1_index)

        return dungeon



# takes rooms and draws them visually on a screen
class DrawDungeon:

    def __init__(self, screen):
        self.screen = screen

    def render(self, dungeon):
        self.screen.fill(bg_colour)
        hallway_colour = (80, 80, 90) # not really a room so just defining it here

        # Drawing hallways
        for x, y in dungeon.hallways:

            rect = pygame.Rect(x * tile_scale, y * tile_scale, tile_scale, tile_scale) # coords, width and height

            pygame.draw.rect(self.screen, hallway_colour, rect)

        for room in dungeon.rooms:

            rect = pygame.Rect(room.x * tile_scale, room.y * tile_scale, room.width * tile_scale, room.height * tile_scale)


            # Grabs room type from Room class and assigns colour based on type
            colour = room_colours.get(room.room_type)

            pygame.draw.rect(self.screen, colour, rect)

            pygame.draw.rect(self.screen, grid_colour, rect, 1)

        pygame.display.flip()



def main():

    pygame.init()

    screen = pygame.display.set_mode((map_width * tile_scale, map_height * tile_scale))

    pygame.display.set_caption("PCG CotN")

    generator = DungeonGenerator(map_width, map_height)

    draw = DrawDungeon(screen)

    dungeon = generator.generate()

    running = True
    clock = pygame.time.Clock()

    while running:

        # basic input handler
        for event in pygame.event.get():

            if event.type == pygame.QUIT:
                running = False

            if event.type == pygame.KEYDOWN:

                if event.key == pygame.K_ESCAPE:
                    running = False

                if event.key == pygame.K_r:
                    dungeon = generator.generate()

        draw.render(dungeon)
        clock.tick(30)

    pygame.quit()


if __name__ == "__main__":
    main()

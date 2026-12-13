// SPDX-License-Identifier: GPL-3.0-or-later
class NeonCircuit extends Model {
    // Bit order N, E, S, W. Every puzzle is generated from a connected route.
    static final DX = [0, 1, 0, -1];
    static final DY = [-1, 0, 1, 0];
    static final BITS = [1, 2, 4, 8];
    static final ROUTES:Array<Array<Int>> = [
        [0,1,7,8,9,15,16,17],
        [0,6,7,8,2,3,4,10,16,22,23],
        [0,1,2,8,14,13,12,18,19,20,21,15,16,10,11,17,23]
    ];
    public var target:Array<Int> = [];
    public var tiles:Array<Int> = [];
    public var selected:Int = 0;
    public var time:Int = 0;
    public var turns:Int = 0;
    public var end:Int = 0;
    public function new() {
        super("neon-circuit", "Neon Circuit", 0x101C32, 0x58E5D0,
            ["Rotate the copper links to connect IN to OUT.",
             "Click a tile or use arrows and Space to rotate.",
             "Clear three boards before their clocks expire.", "P or Esc pauses the circuit."]);
        reset();
    }
    #if flash
    public static function main():Void Shell.boot(new NeonCircuit());
    #end
    override public function reset():Void { super.reset(); setup(); }

    public static function rotate(mask:Int):Int return ((mask << 1) | (mask >> 3)) & 15;
    public function setup():Void {
        target = [for (_ in 0...24) 0];
        var route = ROUTES[level-1];
        end = route[route.length-1];
        target[0] = 8;
        target[end] = 2;
        for (i in 0...route.length-1) {
            var a = route[i]; var b = route[i+1];
            var delta = b-a;
            var d = delta == 1 ? 1 : delta == -1 ? 3 : delta == 6 ? 2 : 0;
            target[a] |= BITS[d];
            target[b] |= BITS[(d+2)%4];
        }
        tiles = target.copy();
        for (i in 0...tiles.length)
            if (tiles[i] != 0) for (_ in 0...(1 + (i+level*3)%3)) tiles[i] = rotate(tiles[i]);
        if (connected()) tiles[0] = rotate(tiles[0]);
        selected = 0;
        time = (40 + level*10)*30;
        turns = 0;
    }
    public function connected():Bool {
        var cell = 0;
        if ((tiles[0] & 8) == 0) return false;
        var seen:Map<Int,Bool> = new Map();
        var stack = [cell];
        while (stack.length > 0) {
            cell = stack.pop();
            if (seen.exists(cell)) continue;
            seen.set(cell, true);
            if (cell == end && (tiles[cell] & 2) != 0) return true;
            for (d in 0...4) {
                var x = cell%6 + DX[d]; var y = Std.int(cell/6) + DY[d];
                if (x < 0 || x >= 6 || y < 0 || y >= 4 || (tiles[cell]&BITS[d]) == 0) continue;
                var next = y*6+x;
                if ((tiles[next]&BITS[(d+2)%4]) != 0) stack.push(next);
            }
        }
        return false;
    }
    public function turn(i:Int):Void {
        if (result != 0 || i < 0 || i >= tiles.length || tiles[i] == 0) return;
        selected = i; tiles[i] = rotate(tiles[i]); turns++;
        if (connected()) {
            score += 500 + Std.int(time/30)*5 - Std.int(Math.min(turns, 200));
            if (level == ROUTES.length) result = 1;
            else { level++; setup(); }
        }
    }
    override public function tick(keys:Map<Int,Bool>):Void {
        if (result == 0 && --time <= 0) result = -1;
    }
    override public function press(key:Int):Void {
        switch (key) {
            case 37: if (selected%6 > 0) selected--;
            case 39: if (selected%6 < 5) selected++;
            case 38: if (selected >= 6) selected -= 6;
            case 40: if (selected < 18) selected += 6;
            case 32: turn(selected);
            default:
        }
    }
    override public function click(x:Float, y:Float):Void {
        if (x >= 104 && x < 536 && y >= 78 && y < 366)
            turn(Std.int((y-78)/72)*6 + Std.int((x-104)/72));
    }
    #if flash
    override public function draw(c:Canvas):Void {
        for (i in 0...24) {
            var x = 104+i%6*72; var y = 78+Std.int(i/6)*72;
            c.box(x+3,y+3,66,66,i == selected ? 0x36505E : 0x192C43);
            if (tiles[i] != 0) {
                c.disk(x+36,y+36,10,0xDFA35D);
                for (d in 0...4) if ((tiles[i]&BITS[d]) != 0)
                    c.line(x+36,y+36,x+36+DX[d]*36,y+36+DY[d]*36,0xDFA35D,10);
            }
        }
        c.label(45, 103, "IN", 18, accent, true);
        c.line(75,114,104,114,accent,5);
        var y = 78+Std.int(end/6)*72+36;
        c.line(536,y,565,y,accent,5); c.label(568,y-12,"OUT",18,accent,true);
        c.label(104,375,"TIME " + Std.int(Math.ceil(time/30)) + " s    ROTATIONS " + turns,18,accent);
    }
    #end
}

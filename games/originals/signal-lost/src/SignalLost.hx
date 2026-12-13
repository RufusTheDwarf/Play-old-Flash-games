// SPDX-License-Identifier: GPL-3.0-or-later
class SignalLost extends Model {
    public static final MAPS:Array<Array<String>> = [
        ["##########","#S..#...E#","#.#.#.##.#","#.#...P..#","#.###.##.#","#B....B..#","##########"],
        ["##########","#S.#....E#","#..#.##..#","##...#B#.#","#.##.#.#.#","#B...P...#","##########"],
        ["##########","#S..#...E#","#.#.#.#..#","#.#B..#P.#","#.###.##.#","#B.......#","##########"]
    ];
    public var board:Array<Array<String>> = [];
    public var x:Int = 0;
    public var y:Int = 0;
    public var cells:Int = 0;
    public var powered:Bool = false;
    public var steps:Int = 0;
    public var feedback:String = "";
    public function new() {
        super("signal-lost","Signal Lost",0x232A36,0xC7B1F4,
            ["Find two power cells in each abandoned sector.",
             "Move one tile with the arrow keys. Walls block you.",
             "Walk onto P to restore power, then reach E.", "Battery drains with each step. P or Esc pauses."]);
        reset();
    }
    #if flash
    public static function main():Void Shell.boot(new SignalLost());
    #end
    override public function reset():Void { super.reset(); setup(); }
    function setup():Void {
        board=[for (row in MAPS[level-1]) row.split("")];
        for (j in 0...board.length) for (i in 0...board[j].length)
            if (board[j][i]=="S") { x=i; y=j; board[j][i]="."; }
        cells=0; powered=false; steps=56-level*4; feedback="Collect the two cells marked B.";
    }
    public function move(dx:Int,dy:Int):Bool {
        if (result!=0 || Math.abs(dx)+Math.abs(dy)!=1) return false;
        var a=x+dx; var b=y+dy;
        if (a<0 || a>=10 || b<0 || b>=7 || board[b][a]=="#") return false;
        var tile=board[b][a];
        if (tile=="E" && !powered) { feedback="Exit locked. Restore power at P."; return false; }
        x=a; y=b; steps--;
        if (tile=="B") { cells++; board[y][x]="."; score+=100; feedback="Cell recovered: "+cells+"/2"; }
        if (tile=="P") {
            if (cells==2) { powered=true; feedback="Power restored. Find the exit."; }
            else feedback="Panel needs two cells.";
        }
        if (tile=="E" && powered) {
            score+=200+steps*5;
            if (level==3) result=1; else { level++; setup(); }
        } else if (steps<=0) result=-1;
        return true;
    }
    override public function press(key:Int):Void {
        switch(key) {
            case 37: move(-1,0);
            case 39: move(1,0);
            case 38: move(0,-1);
            case 40: move(0,1);
            default:
        }
    }
    #if flash
    override public function draw(c:Canvas):Void {
        for (j in 0...7) for (i in 0...10) {
            var a=100+i*44; var b=59+j*44; var tile=board[j][i];
            c.box(a+1,b+1,42,42,tile=="#" ? 0x41495C : 0x30394A);
            if (tile=="#") c.line(a+4,b+6,a+38,b+6,0x606779,2);
            if (tile=="B") { c.box(a+13,b+10,18,25,0xE3C865); c.label(a+16,b+9,"B",16,0x232A36,true); }
            if (tile=="P" || tile=="E") {
                c.box(a+5,b+5,34,34,powered ? 0x65C9A2 : 0x855F80);
                c.label(a+16,b+10,tile,16,0x18242B,true);
            }
        }
        c.disk(122+x*44,81+y*44,14,accent);
        c.disk(125+x*44,77+y*44,5,0xFFFFFF);
        c.label(12,60,"CELLS",15,accent,true); c.label(12,81,cells+"/2",20);
        c.label(12,128,"STEPS",15,accent,true); c.label(12,150,Std.string(steps),20);
        c.label(100,378,feedback,17,accent);
    }
    #end
}

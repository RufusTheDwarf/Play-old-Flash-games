// SPDX-License-Identifier: GPL-3.0-or-later
class Model {
    public var id(default, null):String;
    public var title(default, null):String;
    public var color(default, null):Int;
    public var accent(default, null):Int;
    public var instructions(default, null):Array<String>;
    public var score:Int = 0;
    public var result:Int = 0; // 0 playing, 1 victory, -1 defeat
    public var level:Int = 1;

    public function new(id:String, title:String, color:Int, accent:Int, instructions:Array<String>) {
        this.id = id;
        this.title = title;
        this.color = color;
        this.accent = accent;
        this.instructions = instructions;
    }

    public function reset():Void {
        score = 0;
        result = 0;
        level = 1;
    }

    public function tick(keys:Map<Int, Bool>):Void {}
    public function press(key:Int):Void {}
    public function click(x:Float, y:Float):Void {}

    public static function held(keys:Map<Int, Bool>, key:Int):Bool {
        return keys.exists(key) && keys.get(key) == true;
    }

    public static function clamp(value:Float, low:Float, high:Float):Float {
        return Math.max(low, Math.min(high, value));
    }

    public static function distance2(x:Float, y:Float, a:Float, b:Float):Float {
        return (x-a)*(x-a) + (y-b)*(y-b);
    }

    #if flash
    public function draw(c:Canvas):Void {}
    #end
}

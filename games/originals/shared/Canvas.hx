// SPDX-License-Identifier: GPL-3.0-or-later
import flash.display.Sprite;
import flash.text.TextField;
import flash.text.TextFormat;
import flash.text.TextFieldAutoSize;

class Canvas extends Sprite {
    var labels:Array<TextField> = [];
    var used:Int = 0;

    public function new() {
        super();
        mouseChildren = false;
    }

    public function begin(color:Int):Void {
        graphics.clear();
        used = 0;
        box(0, 0, 640, 420, color);
    }

    public function end():Void {
        for (i in used...labels.length) labels[i].visible = false;
    }

    public function box(x:Float, y:Float, w:Float, h:Float, color:Int, alpha:Float = 1):Void {
        graphics.lineStyle();
        graphics.beginFill(color, alpha);
        graphics.drawRect(x, y, w, h);
        graphics.endFill();
    }

    public function disk(x:Float, y:Float, r:Float, color:Int):Void {
        graphics.lineStyle();
        graphics.beginFill(color);
        graphics.drawCircle(x, y, r);
        graphics.endFill();
    }

    public function line(x:Float, y:Float, a:Float, b:Float, color:Int, width:Float = 2):Void {
        graphics.lineStyle(width, color);
        graphics.moveTo(x, y);
        graphics.lineTo(a, b);
        graphics.lineStyle();
    }

    public function label(x:Float, y:Float, value:String, size:Int = 16, color:Int = 0xF3F0DF, bold:Bool = false):Void {
        if (used == labels.length) {
            var field = new TextField();
            field.selectable = false;
            field.mouseEnabled = false;
            field.autoSize = TextFieldAutoSize.LEFT;
            labels.push(field);
            addChild(field);
        }
        var field = labels[used++];
        field.visible = true;
        field.x = x;
        field.y = y;
        field.defaultTextFormat = new TextFormat("_sans", size, color, bold);
        field.text = value;
    }
}

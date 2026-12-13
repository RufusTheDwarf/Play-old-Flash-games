// SPDX-License-Identifier: GPL-3.0-or-later
import flash.Lib;
import flash.display.Sprite;
import flash.display.StageAlign;
import flash.display.StageScaleMode;
import flash.events.Event;
import flash.events.KeyboardEvent;
import flash.events.MouseEvent;
import flash.net.SharedObject;

class Shell extends Sprite {
    var model:Model;
    var c:Canvas;
    var keys:Map<Int, Bool> = new Map();
    var screen:String = "menu";
    var best:Int = 0;
    var save:Null<SharedObject>;
    var saveStatus:String = "Local best";

    public static function boot(model:Model):Void {
        Lib.current.addChild(new Shell(model));
    }

    public function new(model:Model) {
        super();
        this.model = model;
        c = new Canvas();
        addChild(c);
        if (stage != null) init(); else addEventListener(Event.ADDED_TO_STAGE, attached);
    }

    function attached(e:Event):Void {
        removeEventListener(Event.ADDED_TO_STAGE, attached);
        init();
    }

    function init():Void {
        stage.scaleMode = StageScaleMode.SHOW_ALL;
        stage.align = StageAlign.TOP_LEFT;
        stage.frameRate = 30;
        stage.addEventListener(KeyboardEvent.KEY_DOWN, down);
        stage.addEventListener(KeyboardEvent.KEY_UP, up);
        stage.addEventListener(Event.DEACTIVATE, deactivate);
        stage.addEventListener(MouseEvent.CLICK, mouseClick);
        addEventListener(Event.ENTER_FRAME, frame);
        try {
            save = SharedObject.getLocal("flasharchive_" + model.id);
            var previous:Dynamic = save.data.best;
            if (Std.isOfType(previous, Int) || Std.isOfType(previous, Float)) {
                var n:Float = previous;
                if (n >= 0 && n <= 10000000 && Math.floor(n) == n) best = Std.int(n);
            }
        } catch (e:Dynamic) {
            save = null;
            saveStatus = "Session best";
        }
        draw();
        trace("ORIGINALS READY " + model.id + " BEST " + best);
    }

    function start():Void {
        keys = new Map();
        model.reset();
        screen = "play";
        trace("ORIGINALS START " + model.id);
    }

    function pause():Void {
        if (screen == "play") {
            screen = "pause";
            keys = new Map();
            trace("ORIGINALS PAUSE " + model.id);
        }
    }

    function resume():Void {
        keys = new Map();
        screen = "play";
        trace("ORIGINALS RESUME " + model.id);
    }

    function down(e:KeyboardEvent):Void {
        var key = e.keyCode;
        if (Model.held(keys, key)) return;
        if (screen == "menu" || screen == "end") {
            if (key == 13) start();
        } else if (screen == "pause") {
            if (key == 80 || key == 13 || key == 27) resume();
        } else if (key == 80 || key == 27) {
            pause();
        } else {
            model.press(key);
        }
        keys.set(key, true);
        draw();
    }

    function up(e:KeyboardEvent):Void keys.remove(e.keyCode);

    function deactivate(e:Event):Void {
        keys = new Map();
        pause();
        draw();
    }

    function mouseClick(e:MouseEvent):Void {
        var x = c.mouseX;
        var y = c.mouseY;
        if (x < 0 || x >= 640 || y < 0 || y >= 420) return;
        if (screen == "menu" || screen == "end" || screen == "pause") {
            if (x >= 36 && x <= 274 && y >= 315 && y <= 364) {
                if (screen == "pause") resume(); else start();
            }
        } else {
            model.click(x, y);
        }
        draw();
    }

    function frame(e:Event):Void {
        if (screen == "play") {
            if (model.result == 0) model.tick(keys);
            if (model.result != 0) {
                screen = "end";
                keys = new Map();
                if (model.score > best) {
                    best = model.score;
                    if (save != null) {
                        try {
                            save.data.best = best;
                            save.flush();
                        } catch (e:Dynamic) {
                            saveStatus = "Session best";
                        }
                    }
                }
                trace("ORIGINALS END " + model.id + " " + model.result + " " + model.score);
            }
        }
        draw();
    }

    function draw():Void {
        c.begin(model.color);
        if (screen == "play") {
            model.draw(c);
            c.box(0, 0, 640, 50, 0x10151D);
            c.box(0, 49, 640, 2, model.accent);
            c.label(14, 7, model.title, 22, model.accent, true);
            c.label(280, 13, "STAGE " + model.level + "    SCORE " + model.score, 16);
            c.label(560, 13, "P: pause", 13);
        } else {
            // Distinct menu art generated from the game's own palette.
            for (i in 0...9) {
                c.line(350 + i*25, 0, 650, 300 + i*17, model.accent, 1);
            }
            c.box(0, 0, 640, 420, model.color, 0.82);
            c.box(36, 37, 4, 235, model.accent);
            c.label(52, 35, "FLASH ARCHIVE / ORIGINALS", 16, model.accent, true);
            var heading = screen == "pause" ? "PAUSED" :
                screen == "end" ? (model.result == 1 ? "MISSION CLEAR" : "GAME OVER") : model.title.toUpperCase();
            c.label(52, 76, heading, 35, 0xF3F0DF, true);
            if (screen == "end") {
                c.label(52, 143, "Final score: " + model.score, 24);
            } else if (screen == "pause") {
                c.label(52, 145, "Simulation stopped. Press Enter to resume.", 18);
            } else {
                for (i in 0...model.instructions.length)
                    c.label(52, 140 + i*31, model.instructions[i], 17);
            }
            c.label(52, 276, saveStatus + ": " + best, 18, model.accent);
            c.box(36, 315, 238, 49, model.accent);
            c.label(50, 325, screen == "pause" ? "RESUME / ENTER" : screen == "end" ? "RETRY / ENTER" : "START / ENTER", 21, 0x10151D, true);
            c.label(36, 387, "Onlyrutsuu  /  Offline  /  GPL-3.0-or-later", 13);
        }
        c.end();
    }
}

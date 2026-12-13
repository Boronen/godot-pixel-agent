extends SceneTree

func _init() -> void:
    verify.call_deferred()


func verify() -> void:
    check_animation("pixel/knight_walk", "walk", 4, 24, 8.0, true)
    check_animation("pixel/explosion", "explosion", 6, 48, 20.0, false)
    check_animation("pixel/slash", "slash", 6, 48, 20.0, false)
    check_animation("nested folder/hero", "run fast", 2, 13, 12.5, true, 7)
    var demo := load("res://preview.tscn").instantiate() as Node2D
    root.add_child(demo)
    assert(demo.get_node("Walk").is_playing())
    assert(demo.get_node("Explosion").is_playing())
    assert(demo.get_node("Slash").is_playing())
    await create_timer(0.5).timeout
    assert(demo.get_node("Walk").is_playing())
    assert(not demo.get_node("Explosion").visible)
    assert(not demo.get_node("Slash").visible)
    await create_timer(0.45).timeout
    assert(demo.get_node("Explosion").visible)
    assert(demo.get_node("Slash").visible)
    print("verified playback")
    quit()


func check_animation(path: String, anim: StringName, count: int, width: int,
        fps: float, loops: bool, height: int = 0) -> void:
    if height == 0:
        height = width
    var frames := load("res://" + path + ".tres") as SpriteFrames
    assert(frames != null)
    assert(frames.get_animation_names().size() == 1)
    assert(frames.has_animation(anim))
    assert(frames.get_frame_count(anim) == count)
    assert(frames.get_animation_speed(anim) == fps)
    assert(frames.get_animation_loop(anim) == loops)
    var sprite := AnimatedSprite2D.new()
    sprite.sprite_frames = frames
    sprite.play(anim)
    assert(sprite.animation == anim)
    sprite.free()
    for i in count:
        assert(frames.get_frame_duration(anim, i) == 1.0)
        var frame := frames.get_frame_texture(anim, i) as AtlasTexture
        assert(frame.region == Rect2(i * width, 0, width, height))
        assert(frame.atlas.resource_path == "res://" + path + ".png")
        assert(frame.atlas.get_size() == Vector2(width * count, height))
    print("verified ", path)

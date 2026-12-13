extends Node2D


func _ready() -> void:
    for effect in [$Explosion, $Slash]:
        effect.animation_finished.connect(effect.hide)
    replay()


func replay() -> void:
    # Each one-shot finishes and hides before the timer starts a fresh playback.
    for effect in [$Explosion, $Slash]:
        effect.stop()
        effect.show()
        effect.play()

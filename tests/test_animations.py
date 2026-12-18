"""Unit tests for all registered Christmas animations."""

import unittest

from xmaslights.animations import ANIMATION_REGISTRY, create_animation, list_animations


class TestAnimations(unittest.TestCase):
    def test_at_least_ten_animations_registered(self) -> None:
        anims = list_animations()
        self.assertGreaterEqual(len(anims), 10)
        self.assertEqual(len(anims), len(ANIMATION_REGISTRY))

    def test_every_animation_renders_valid_rgb_frames(self) -> None:
        num_pixels = 300
        for name in ANIMATION_REGISTRY:
            anim = create_animation(name, num_pixels=num_pixels)
            anim.reset()
            for t in (0.0, 0.25, 1.0, 3.7):
                frame = anim.render(t)
                self.assertEqual(len(frame), num_pixels, f"{name} wrong frame length")
                for r, g, b in frame:
                    self.assertTrue(0 <= r <= 255 and 0 <= g <= 255 and 0 <= b <= 255)

    def test_alternating_rotates_colors_over_time(self) -> None:
        anim = create_animation(
            "alternating",
            num_pixels=12,
            palette="classic",
            group_size=3,
            step_interval_s=0.5,
        )
        f0 = anim.render(0.0)
        f1 = anim.render(0.5)
        self.assertEqual(f0[0], f0[1])
        self.assertEqual(f0[1], f0[2])
        self.assertNotEqual(f0[0], f0[3])
        self.assertNotEqual(f0[0], f1[0])

    def test_string_segments_matches_50_led_strings(self) -> None:
        anim = create_animation(
            "string_segments",
            num_pixels=300,
            palette="classic",
            leds_per_string=50,
            step_interval_s=1.0,
        )
        f0 = anim.render(0.0)
        self.assertEqual(len(set(f0[0:50])), 1)
        self.assertEqual(len(set(f0[50:100])), 1)
        self.assertNotEqual(f0[0], f0[50])
        self.assertEqual(f0[0], f0[100])

    def test_unknown_animation_raises(self) -> None:
        with self.assertRaises(ValueError):
            create_animation("nonexistent_anim", num_pixels=300)


if __name__ == "__main__":
    unittest.main()

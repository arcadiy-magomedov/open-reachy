class DualMatrix:
    def __init__(self, spi, chip_select, brightness=2):
        self.spi = spi
        self.chip_select = chip_select
        chip_select(1)
        self.register(12, 0, 0)
        self.register(15, 0, 0)
        self.register(9, 0, 0)
        self.register(11, 7, 7)
        self.set_brightness(brightness)
        self.show((0,) * 8, (0,) * 8)
        self.register(12, 1, 1)

    def register(self, address, left, right):
        self.chip_select(0)
        try:
            # The far/right module receives the first word in the daisy chain.
            self.spi.write(bytes((address, right, address, left)))
        finally:
            self.chip_select(1)

    def set_brightness(self, brightness):
        if isinstance(brightness, bool) or not isinstance(brightness, int):
            raise ValueError("brightness must be an integer")
        if not 0 <= brightness <= 5:
            raise ValueError("brightness must be between 0 and 5")
        self.register(10, brightness, brightness)

    def show(self, left, right):
        for rows in (left, right):
            if len(rows) != 8 or any(isinstance(v, bool) or not isinstance(v, int)
                                     or not 0 <= v <= 255 for v in rows):
                raise ValueError("matrix requires eight byte rows")
        for row in range(8):
            self.register(row + 1, left[row], right[row])

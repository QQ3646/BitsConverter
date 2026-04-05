import os
import sys
import math

# --- Кроссплатформенный обработчик нажатий клавиш ---
if os.name == 'nt':
    import msvcrt
    def get_key():
        ch = msvcrt.getch()
        if ch == b'\x03': return 'ctrl-c' # Ctrl-C
        if ch in (b'\x00', b'\xe0'): 
            ch2 = msvcrt.getch()
            if ch2 == b'H': return 'up'
            if ch2 == b'P': return 'down'
            if ch2 == b'K': return 'left'
            if ch2 == b'M': return 'right'
            return None
        try:
            return ch.decode('utf-8').lower()
        except:
            return None
else:
    import tty
    import termios
    def get_key():
        fd = sys.stdin.fileno()
        old_settings = termios.tcgetattr(fd)
        try:
            tty.setraw(sys.stdin.fileno())
            ch = sys.stdin.read(1)
            if ch == '\x03': return 'ctrl-c' # Ctrl-C
            if ch == '\x1b': 
                ch2 = sys.stdin.read(2)
                if ch2 == '[A': return 'up'
                if ch2 == '[B': return 'down'
                if ch2 == '[D': return 'left'
                if ch2 == '[C': return 'right'
                return 'esc'
            return ch.lower()
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)

class AppState:
    def __init__(self):
        self.bases = ['Dec', 'Hex', 'Oct', 'Bin']
        self.base_idx = 0
        
        self.types = [
            (8, False, 'u8'), (8, True, 'i8'),
            (16, False, 'u16'), (16, True, 'i16'),
            (32, False, 'u32'), (32, True, 'i32'),
            (64, False, 'u64'), (64, True, 'i64'),
            (128, False, 'u128'), (128, True, 'i128')
        ]
        self.type_idx = 5
        self.value = 123
        self.mode = 'view'
        self.input_buffer = ""
        self.error_msg = ""

    def get_current_type(self):
        return self.types[self.type_idx]

    def get_current_base_str(self):
        base = self.bases[self.base_idx]
        if base == 'Dec': return str(self.value)
        if base == 'Hex': return hex(self.value)
        if base == 'Oct': return oct(self.value)
        if base == 'Bin': return bin(self.value)

    def get_bit_string(self):
        bits, signed, _ = self.get_current_type()
        
        if signed:
            min_v = -(1 << (bits - 1))
            max_v = (1 << (bits - 1)) - 1
        else:
            min_v = 0
            max_v = (1 << bits) - 1

        if not (min_v <= self.value <= max_v):
            return None, "OVERFLOW"

        val = (1 << bits) + self.value if self.value < 0 else self.value
        bin_str = format(val, f'0{bits}b')
        return bin_str, "OK"

def clear_screen():
    os.system('cls' if os.name == 'nt' else 'clear')

def draw(state):
    clear_screen()
    bits, signed, type_name = state.get_current_type()
    base_name = state.bases[state.base_idx]
    
    if state.mode == 'edit':
        val_str = (state.input_buffer + "_")[-53:]
        color_val = "\033[93m"
    else:
        if state.error_msg:
            val_str = state.error_msg[:53]
            color_val = "\033[91m"
        else:
            val_str = str(state.get_current_base_str())[:53]
            color_val = "\033[92m"

    bin_str, status = state.get_bit_string()
    
    if status == "OK":
        formatted_bin = ' '.join(bin_str[i:i+8] for i in range(0, len(bin_str), 8))
        if len(formatted_bin) > 53: 
            formatted_bin = formatted_bin[:24] + " ... " + formatted_bin[-24:]
    else:
        formatted_bin = ">>> OVERFLOW <<<"

    W1 = 7
    W2 = 13
    W_RIGHT = W2*4 + 3 
    
    # Шапка
    print("┌" + "─"*W1 + "┬" + "─"*W_RIGHT + "┐")
    print(f"│\033[96m{base_name:^{W1}}\033[0m│ {color_val}{val_str:<53}\033[0m │")
    print("├" + "─"*W1 + "┼" + "─"*W_RIGHT + "┤")
    print(f"│\033[95m{type_name:^{W1}}\033[0m│ {formatted_bin:<53} │")
    print("├" + "─"*W1 + "┼" + "─"*W2 + "┬" + "─"*W2 + "┬" + "─"*W2 + "┬" + "─"*W2 + "┤")
    
    if status == "OK":
        # Заголовок колонок сетки (+3, +2, +1, +0 - смещение байтов внутри строки)
        col_headers = [f"\033[90m{'+'+str(3-i):^{W2}}\033[0m" for i in range(4)]
        print(f"│\033[90m{'Bytes':^{W1}}\033[0m│" + "│".join(col_headers) + "│")
        print("├" + "─"*W1 + "┼" + "─"*W2 + "┼" + "─"*W2 + "┼" + "─"*W2 + "┼" + "─"*W2 + "┤")
        
        bytes_count = bits // 8
        rows = math.ceil(bytes_count / 4)
        
        # ТАБЛИЦА РАСТЕТ ВНИЗ (r = 0 это младшие байты)
        for r in range(rows):
            cells = []
            for c in range(4):
                byte_idx = r * 4 + (3 - c)
                
                if byte_idx < bytes_count:
                    start_bit = (bytes_count - 1 - byte_idx) * 8
                    byte_str = bin_str[start_bit : start_bit+8]
                    
                    colored_bits = ""
                    for bit in byte_str:
                        if bit == '1':
                            colored_bits += "\033[1;32m1\033[0m"
                        else:
                            colored_bits += "\033[90m0\033[0m"
                    
                    cells.append(f"  {colored_bits}   ")
                else:
                    # Пустые ячейки (например для u8, u16)
                    cells.append(" " * W2)
            
            # Индексы байтов (выравниваем вправо, чтобы выглядело аккуратно возле разделителя)
            high_b = min(bytes_count - 1, r * 4 + 3)
            low_b = r * 4
            label = f"{high_b}-{low_b}" if high_b != low_b else f"{low_b}"
            
            row_content = "│".join(cells)
            # label:>6 делает отступ слева, чтобы дефисы не прыгали (ровно 6 символов + 1 пробел)
            print(f"│\033[90m{label:>6} \033[0m│{row_content}│")

    else:
        col_headers = [" "*W2 for _ in range(4)]
        print(f"│\033[90m{'Bytes':^{W1}}\033[0m│" + "│".join(col_headers) + "│")
        print("├" + "─"*W1 + "┼" + "─"*W2 + "┼" + "─"*W2 + "┼" + "─"*W2 + "┼" + "─"*W2 + "┤")
        over = "\033[91mOVERFLOW\033[0m"
        print(f"│{'---':^{W1}}│{over:^{W2+9}}│{over:^{W2+9}}│{over:^{W2+9}}│{over:^{W2+9}}│")

    print("└" + "─"*W1 + "┴" + "─"*W2 + "┴" + "─"*W2 + "┴" + "─"*W2 + "┴" + "─"*W2 + "┘")
    
    print("\n \033[90m[↑/↓, k/j]\033[0m База (Dec/Hex/..)  \033[90m[←/→, h/l]\033[0m Тип данных (i32/u8/..)")
    if state.mode == 'view':
        print(" \033[90m[Enter, i]\033[0m Ввести число       \033[90m[q, Ctrl-C]\033[0m Выход")
    else:
        print(" \033[90m[Enter]\033[0m Подтвердить        \033[90m[Esc]\033[0m Отмена")


def main():
    state = AppState()

    while True:
        draw(state)
        
        if state.mode == 'edit':
            key = get_key()
            if key == 'ctrl-c':
                break
            if key in ('\r', '\n', 'enter'): 
                try:
                    if state.input_buffer.strip():
                        state.value = int(state.input_buffer, 0)
                    state.error_msg = ""
                except ValueError:
                    state.error_msg = "ОШИБКА: Неверный формат"
                state.mode = 'view'
            elif key == 'esc':
                state.mode = 'view'
                state.error_msg = ""
            elif key in ('\x08', '\x7f', 'backspace'):
                state.input_buffer = state.input_buffer[:-1]
            elif key and len(key) == 1:
                state.input_buffer += key
            continue

        key = get_key()
        if not key:
            continue

        if key in ('q', 'й', 'ctrl-c'):
            clear_screen()
            break
            
        elif key in ('\r', '\n', 'enter', 'i', 'ш'):
            state.mode = 'edit'
            state.input_buffer = ""
            state.error_msg = ""

        elif key in ('up', 'k', 'л'):
            state.base_idx = (state.base_idx - 1) % len(state.bases)
        elif key in ('down', 'j', 'о'):
            state.base_idx = (state.base_idx + 1) % len(state.bases)
            
        elif key in ('left', 'h', 'р'):
            state.type_idx = (state.type_idx - 1) % len(state.types)
        elif key in ('right', 'l', 'д'):
            state.type_idx = (state.type_idx + 1) % len(state.types)

if __name__ == "__main__":
    if os.name == 'nt': os.system('') 
    try:
        main()
    except KeyboardInterrupt:
        clear_screen()
        sys.exit(0)

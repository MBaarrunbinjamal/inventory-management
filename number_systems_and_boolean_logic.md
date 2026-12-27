# Number Systems and Boolean Logic Evidence

## Worked examples

1. Decimal 255 = binary `11111111` = octal `377` = hexadecimal `FF`.
2. Decimal 42 = binary `101010` = octal `52` = hexadecimal `2A`.
3. A 100 x 100 RGB image at 8 bits per channel uses `100 x 100 x 3 = 30,000` bytes before metadata or compression.

## Low-stock decision

Let A mean stock is at or below reorder level and B mean stock is at or below reorder point. The alert condition is `A OR B`.

| A | B | Alert |
|---|---|---|
| 0 | 0 | 0 |
| 0 | 1 | 1 |
| 1 | 0 | 1 |
| 1 | 1 | 1 |

## Notification decision

Let R mean a recipient was entered and P mean the mailer request succeeded. A completed notification is `R AND P`.

| R | P | Complete |
|---|---|---|
| 0 | 0 | 0 |
| 0 | 1 | 0 |
| 1 | 0 | 0 |
| 1 | 1 | 1 |

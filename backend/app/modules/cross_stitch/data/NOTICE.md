# DMC colour table

`dmc_floss.csv` lists 454 DMC six-strand embroidery floss colours with approximate
screen RGB values. DMC is a trademark of DMC; RGB values are approximations of real
thread colours and vary by screen and printer.

Source: the `floss` dataset of the R package **dmc** by Sharla Gelfand
(https://github.com/sharlagelfand/dmc, MIT License, Copyright (c) 2020 Sharla Gelfand),
itself compiled from https://github.com/adrianj/CrossStitchCreator/.
We applied that package's documented corrections (hex/RGB fixes for 309, 3609, 225,
210, 3755, 3849, 3848, 890, 3830 and its name clean-up rules) and kept only
`code, name, r, g, b`.

MIT License text: Permission is hereby granted, free of charge, to any person obtaining a
copy of this software and associated documentation files (the "Software"), to deal in the
Software without restriction, including without limitation the rights to use, copy, modify,
merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit
persons to whom the Software is furnished to do so, subject to the following conditions:
The above copyright notice and this permission notice shall be included in all copies or
substantial portions of the Software. THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY
OF ANY KIND, EXPRESS OR IMPLIED.

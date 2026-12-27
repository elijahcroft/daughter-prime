# Some of her lines

I picked these by hand from about 1,400 short runs. Most runs ramble, and "I will come too. I will come too." is typical.
The translations are by Claude. If you read Chinese and one is wrong, please open an issue.

| Word she was given | She wrote | In English | Seed | Heat |
|---|---|---|---|---|
| 月 (moon) | 月兒。我聽見你的歌。 | Moon. I can hear your song. | 32000 | 0.6 |
| 山 (mountain) | 山中有月亮。每年都在。 | There is a moon in the mountains. It is there every year. | 28011 | 0.6 |
| 雪 (snow) | 雪中有你。 | In the snow, there is you. | 26010 | 0.6 |
| 今夜的月 (tonight's moon) | 今夜的月亮。我說你的名字。你的。 | Tonight's moon. I say your name. Yours. | 2001 | 0.6 |
| 詩 (poem) | 詩。我知道你的聲音。你也有名字。你的歌。 | Poem. I know your voice. You have a name too. Your song. | 28016 | 0.6 |
| 夜 (night) | 夜雨來。月兒也歌。 | Night rain comes. The moon sings too. | 14005 | 0.6 |

To see one again, save the hidden program and give it the same seed:

```
python read_daughter.py --source
python -c "import random, hidden_program as her; random.seed(32000); her.write(40, .6, '~月')"
```

She prints what comes after the word you gave her. A `~` is where one poem ends and the next begins.

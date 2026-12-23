# 逐条变化

仅列回答发生变化的组合。以冻结基线为对照。

|题号|检索|实验|结果|问题|参考|原答|新答|
|---|---|---|---|---|---|---|---|
|18|Rerank|filter|修复|When is Caroline going to the transgender conference?|July 2023|2023-09|2023-07|
|18|Rerank|both|修复|When is Caroline going to the transgender conference?|July 2023|2023-09|2023-07|
|19|Graph|retry|拒答转误答|Where has Melanie camped?|beach, mountains, forest|insufficient information|the beach|
|19|Graph|both|拒答转误答|Where has Melanie camped?|beach, mountains, forest|insufficient information|the beach|
|19|GraphRerank|filter|仍对|Where has Melanie camped?|beach, mountains, forest|beach, mountains, forest|the beach, the mountains, the forest|
|19|GraphRerank|both|仍对|Where has Melanie camped?|beach, mountains, forest|beach, mountains, forest|the beach, the mountains, the forest|
|19|Rerank|retry|修复|Where has Melanie camped?|beach, mountains, forest|insufficient information|the beach, the mountains, the forest|
|19|Rerank|filter|修复|Where has Melanie camped?|beach, mountains, forest|insufficient information|the beach, the mountains, the forest|
|19|Rerank|both|修复|Where has Melanie camped?|beach, mountains, forest|insufficient information|the beach, the mountains, the forest|
|103|GraphRerank|retry|转拒答|What book did Caroline recommend to Melanie?|"Becoming Nicole"|Insufficient information|insufficient information|
|103|GraphRerank|filter|修复|What book did Caroline recommend to Melanie?|"Becoming Nicole"|Insufficient information|Becoming Nicole|
|103|GraphRerank|both|修复|What book did Caroline recommend to Melanie?|"Becoming Nicole"|Insufficient information|Becoming Nicole|
|118|Graph|filter|转拒答|How did Melanie feel while watching the meteor shower?|in awe of the universe|amazed, at one with the universe, awe-inspiring|insufficient information|
|118|GraphRerank|filter|答对转误答|How did Melanie feel while watching the meteor shower?|in awe of the universe|Awe-inspiring, tiny, at one with the universe|Awe-inspiring|
|118|GraphRerank|both|答对转误答|How did Melanie feel while watching the meteor shower?|in awe of the universe|Awe-inspiring, tiny, at one with the universe|Awe-inspiring|
|118|Rerank|retry|修复|How did Melanie feel while watching the meteor shower?|in awe of the universe|insufficient information|Awe-inspiring, at one with the universe, tiny, in awe of the universe, awesome|
|118|Rerank|both|修复|How did Melanie feel while watching the meteor shower?|in awe of the universe|insufficient information|Awe-inspiring, at one with the universe, tiny, in awe of the universe|
|156|Graph|retry|修复|What Jon thinks the ideal dance studio should look like?|By the water, with natural light and Marley flooring|insufficient information|By the water, with great natural light, and Marley flooring.|
|156|Graph|both|修复|What Jon thinks the ideal dance studio should look like?|By the water, with natural light and Marley flooring|insufficient information|Ideal dance studio by the water with Marley flooring.|
|156|GraphRerank|retry|修复|What Jon thinks the ideal dance studio should look like?|By the water, with natural light and Marley flooring|insufficient information|Downtown location, natural light, good size, Marley flooring with bounce, and a view by the water.|
|156|GraphRerank|filter|拒答转误答|What Jon thinks the ideal dance studio should look like?|By the water, with natural light and Marley flooring|insufficient information|Jon thinks the ideal dance studio should be downtown, have natural light, be large enough, have a good dance floor with enough bounce, and use Marley flooring.|
|156|GraphRerank|both|拒答转误答|What Jon thinks the ideal dance studio should look like?|By the water, with natural light and Marley flooring|insufficient information|Jon thinks the ideal dance studio should be downtown, have natural light, be large enough, have a good dance floor with enough bounce, and use Marley flooring.|
|156|Rerank|filter|答对转误答|What Jon thinks the ideal dance studio should look like?|By the water, with natural light and Marley flooring|Jon thinks the ideal dance studio should be by the water, downtown, have natural light, be large enough for him and his students, and have Marley flooring.|Jon thinks the ideal dance studio should be by the water, downtown, have natural light, include a good dance floor with enough bounce, and use Marley flooring.|
|156|Rerank|both|答对转误答|What Jon thinks the ideal dance studio should look like?|By the water, with natural light and Marley flooring|Jon thinks the ideal dance studio should be by the water, downtown, have natural light, be large enough for him and his students, and have Marley flooring.|Jon thinks the ideal dance studio should be by the water, downtown, have natural light, include a good dance floor with enough bounce, and use Marley flooring.|
|201|Rerank|retry|修复|What did Jon say about Gina's progress with her store?|hard work's paying off|insufficient information|"Way to go, hard work's paying off!" (2023-02-01); "All your hard work really paid off - congrats!" (2023-01-29); "you're awesome with your store" (2023-03-23); "Congrats on your store, Gina! Happy for you! It looks sick" (2023-06-21)|
|201|Rerank|filter|修复|What did Jon say about Gina's progress with her store?|hard work's paying off|insufficient information|Jon said Gina found the perfect spot for her store and that her hard work was paying off.|
|201|Rerank|both|修复|What did Jon say about Gina's progress with her store?|hard work's paying off|insufficient information|Jon said Gina found the perfect spot for her store and that her hard work was paying off.|
|224|Graph|filter|仍错|How does Gina describe the feeling that dance brings?|magical|joy|expressing yourself and finding happiness|
|224|Graph|both|仍错|How does Gina describe the feeling that dance brings?|magical|joy|expressing yourself and finding happiness|
|224|Rerank|filter|答对转误答|How does Gina describe the feeling that dance brings?|magical|magical|magical, like air, awesome for expressing yourself and finding happiness, stress fix|
|224|Rerank|both|答对转误答|How does Gina describe the feeling that dance brings?|magical|magical|magical, like air, awesome for expressing yourself and finding happiness, stress fix|
|229|Rerank|retry|修复|According to Gina, what makes Jon a perfect mentor and guide?|His positivity and determination|insufficient information|Your positivity and determination|
|229|Rerank|filter|修复|According to Gina, what makes Jon a perfect mentor and guide?|His positivity and determination|insufficient information|positivity and determination|
|229|Rerank|both|修复|According to Gina, what makes Jon a perfect mentor and guide?|His positivity and determination|insufficient information|positivity and determination|
|297|GraphRerank|filter|仍对|What is John's main focus in local politics?|Improving education and infrastructure|education and infrastructure|Education and infrastructure|
|297|GraphRerank|both|仍对|What is John's main focus in local politics?|Improving education and infrastructure|education and infrastructure|Education and infrastructure|
|297|Rerank|retry|修复|What is John's main focus in local politics?|Improving education and infrastructure|insufficient information|improving education and infrastructure|
|297|Rerank|filter|修复|What is John's main focus in local politics?|Improving education and infrastructure|insufficient information|education and infrastructure|
|297|Rerank|both|修复|What is John's main focus in local politics?|Improving education and infrastructure|insufficient information|education and infrastructure|
|305|Graph|retry|修复|Who inspired Maria to start volunteering?|Her aunt|insufficient information|her aunt|
|305|Graph|filter|修复|Who inspired Maria to start volunteering?|Her aunt|insufficient information|Her aunt|
|305|Graph|both|修复|Who inspired Maria to start volunteering?|Her aunt|insufficient information|Her aunt|
|305|GraphRerank|retry|修复|Who inspired Maria to start volunteering?|Her aunt|insufficient information|inspired by her aunt|
|305|GraphRerank|filter|修复|Who inspired Maria to start volunteering?|Her aunt|insufficient information|Her aunt|
|305|GraphRerank|both|修复|Who inspired Maria to start volunteering?|Her aunt|insufficient information|Her aunt|
|305|Rerank|filter|仍对|Who inspired Maria to start volunteering?|Her aunt|inspired by her aunt|Her aunt|
|305|Rerank|both|仍对|Who inspired Maria to start volunteering?|Her aunt|inspired by her aunt|Her aunt|
|315|Graph|filter|仍对|What areas is John particularly interested in for policymaking?|education and infrastructure|education and infrastructure|education, infrastructure|
|315|Graph|both|仍对|What areas is John particularly interested in for policymaking?|education and infrastructure|education and infrastructure|education, infrastructure|
|315|Rerank|filter|修复|What areas is John particularly interested in for policymaking?|education and infrastructure|education, infrastructure, veterans|education, infrastructure|
|315|Rerank|both|修复|What areas is John particularly interested in for policymaking?|education and infrastructure|education, infrastructure, veterans|education, infrastructure|
|365|Graph|filter|仍对|What did John do the week before August 3, 2023 involving his kids?|Had a meaningful experience at a military memorial|Last week, John had a meaningful experience at a military memorial with his kids.|John had a meaningful experience at a military memorial with his kids.|
|365|Graph|both|仍对|What did John do the week before August 3, 2023 involving his kids?|Had a meaningful experience at a military memorial|Last week, John had a meaningful experience at a military memorial with his kids.|John had a meaningful experience at a military memorial with his kids.|
|365|GraphRerank|filter|仍对|What did John do the week before August 3, 2023 involving his kids?|Had a meaningful experience at a military memorial|Last week, John had a meaningful experience at a military memorial with his kids.|John had a meaningful experience at a military memorial with his kids.|
|365|GraphRerank|both|仍对|What did John do the week before August 3, 2023 involving his kids?|Had a meaningful experience at a military memorial|Last week, John had a meaningful experience at a military memorial with his kids.|John had a meaningful experience at a military memorial with his kids.|
|365|Rerank|retry|修复|What did John do the week before August 3, 2023 involving his kids?|Had a meaningful experience at a military memorial|insufficient information|Visited a military memorial|
|365|Rerank|filter|修复|What did John do the week before August 3, 2023 involving his kids?|Had a meaningful experience at a military memorial|insufficient information|John had a meaningful experience at a military memorial with his kids.|
|365|Rerank|both|修复|What did John do the week before August 3, 2023 involving his kids?|Had a meaningful experience at a military memorial|insufficient information|John had a meaningful experience at a military memorial with his kids.|
|371|GraphRerank|retry|修复|What did John do to help his community last year in his hometown?|Helped renovate a rundown community center.|insufficient information|Helped renovate a rundown community center back home.|
|371|GraphRerank|filter|修复|What did John do to help his community last year in his hometown?|Helped renovate a rundown community center.|insufficient information|John renovated a rundown community center.|
|371|GraphRerank|both|修复|What did John do to help his community last year in his hometown?|Helped renovate a rundown community center.|insufficient information|John renovated a rundown community center.|
|371|Rerank|filter|仍对|What did John do to help his community last year in his hometown?|Helped renovate a rundown community center.|renovated a rundown community center|John renovated a rundown community center.|
|371|Rerank|both|仍对|What did John do to help his community last year in his hometown?|Helped renovate a rundown community center.|renovated a rundown community center|John renovated a rundown community center.|
|381|GraphRerank|retry|修复|What is John currently doing as a volunteer in August 2023?|mentoring students at a local school|insufficient information|volunteering as a mentor for a local school|
|381|GraphRerank|filter|修复|What is John currently doing as a volunteer in August 2023?|mentoring students at a local school|insufficient information|Volunteering as a mentor for a local school|
|381|GraphRerank|both|修复|What is John currently doing as a volunteer in August 2023?|mentoring students at a local school|insufficient information|Volunteering as a mentor for a local school|
|488|GraphRerank|retry|修复|What flavor of ice cream did Nate make for his friend on 25 February, 2022?|chocolate and vanilla swirl|insufficient information|chocolate and vanilla swirl|
|488|GraphRerank|filter|修复|What flavor of ice cream did Nate make for his friend on 25 February, 2022?|chocolate and vanilla swirl|insufficient information|chocolate and vanilla swirl|
|488|GraphRerank|both|修复|What flavor of ice cream did Nate make for his friend on 25 February, 2022?|chocolate and vanilla swirl|insufficient information|chocolate and vanilla swirl|
|521|Rerank|filter|修复|What did Joanna discover at the library in Woodhaven?|cool old book collection|a super cool book from the 1900s with stories and sketches|a cool old book collection|
|521|Rerank|both|修复|What did Joanna discover at the library in Woodhaven?|cool old book collection|a super cool book from the 1900s with stories and sketches|a cool old book collection|
|670|GraphRerank|filter|转拒答|How did John get introduced to basketball?|Dad signed him up for a local league|John was introduced to basketball at age ten when his dad signed him up for a local league.|insufficient information|
|670|GraphRerank|both|仍对|How did John get introduced to basketball?|Dad signed him up for a local league|John was introduced to basketball at age ten when his dad signed him up for a local league.|When he turned ten, his dad signed him up for a local league.|
|670|Rerank|retry|修复|How did John get introduced to basketball?|Dad signed him up for a local league|insufficient information|When he turned ten, his dad signed him up for a local league.|
|670|Rerank|both|修复|How did John get introduced to basketball?|Dad signed him up for a local league|insufficient information|When he turned ten, his dad signed him up for a local league.|
|683|Graph|retry|修复|How was John's experience in New York City?|Amazing|insufficient information|amazing, awesome, must-visit|
|683|Graph|filter|修复|How was John's experience in New York City?|Amazing|insufficient information|amazing|
|683|Graph|both|修复|How was John's experience in New York City?|Amazing|insufficient information|amazing|
|683|GraphRerank|retry|修复|How was John's experience in New York City?|Amazing|insufficient information|amazing, awesome, great|
|683|GraphRerank|filter|修复|How was John's experience in New York City?|Amazing|insufficient information|amazing|
|683|GraphRerank|both|修复|How was John's experience in New York City?|Amazing|insufficient information|amazing|
|683|Rerank|filter|仍对|How was John's experience in New York City?|Amazing|John described his experience in New York City as amazing, incredible, and an adventure he would never forget, highlighting the culture, food, energy, diversity, and the support from fans at games.|amazing|
|683|Rerank|both|仍对|How was John's experience in New York City?|Amazing|John described his experience in New York City as amazing, incredible, and an adventure he would never forget, highlighting the culture, food, energy, diversity, and the support from fans at games.|amazing|
|692|GraphRerank|filter|仍对|What book recommendation did Tim give to John for the trip?|A fantasy novel by Patrick Rothfuss|The Name of the Wind by Patrick Rothfuss|fantasy novel by Patrick Rothfuss|
|692|GraphRerank|both|仍对|What book recommendation did Tim give to John for the trip?|A fantasy novel by Patrick Rothfuss|The Name of the Wind by Patrick Rothfuss|fantasy novel by Patrick Rothfuss|
|692|Rerank|filter|修复|What book recommendation did Tim give to John for the trip?|A fantasy novel by Patrick Rothfuss|The Alchemist|fantasy novel by Patrick Rothfuss|
|692|Rerank|both|修复|What book recommendation did Tim give to John for the trip?|A fantasy novel by Patrick Rothfuss|The Alchemist|fantasy novel by Patrick Rothfuss|
|708|GraphRerank|filter|转拒答|What does John write on the whiteboard to help him stay motivated?|motivational quotes and strategies|motivational quotes and strategies|insufficient information|
|708|Rerank|both|修复|What does John write on the whiteboard to help him stay motivated?|motivational quotes and strategies|insufficient information|motivational quotes and strategies|
|727|Graph|filter|仍对|Where was the forest picture shared by John on December 1,2023 taken?|near his hometown|near John's hometown|near his hometown|
|727|Graph|both|仍对|Where was the forest picture shared by John on December 1,2023 taken?|near his hometown|near John's hometown|near his hometown|
|727|GraphRerank|filter|仍对|Where was the forest picture shared by John on December 1,2023 taken?|near his hometown|near John's hometown|near his hometown|
|727|GraphRerank|both|仍对|Where was the forest picture shared by John on December 1,2023 taken?|near his hometown|near John's hometown|near his hometown|
|727|Rerank|retry|修复|Where was the forest picture shared by John on December 1,2023 taken?|near his hometown|insufficient information|near John's hometown|
|727|Rerank|filter|修复|Where was the forest picture shared by John on December 1,2023 taken?|near his hometown|insufficient information|near John's hometown|
|727|Rerank|both|修复|Where was the forest picture shared by John on December 1,2023 taken?|near his hometown|insufficient information|near John's hometown|
|818|Graph|retry|修复|What did Audrey eat for dinner on October 24, 2023?|sushi|insufficient information|Audrey ate sushi.|
|818|Graph|both|修复|What did Audrey eat for dinner on October 24, 2023?|sushi|insufficient information|Audrey ate sushi.|
|818|GraphRerank|filter|转拒答|What did Audrey eat for dinner on October 24, 2023?|sushi|Sushi|insufficient information|
|818|Rerank|retry|修复|What did Audrey eat for dinner on October 24, 2023?|sushi|insufficient information|sushi|
|818|Rerank|filter|修复|What did Audrey eat for dinner on October 24, 2023?|sushi|insufficient information|sushi|
|818|Rerank|both|修复|What did Audrey eat for dinner on October 24, 2023?|sushi|insufficient information|sushi|
|844|GraphRerank|filter|仍对|What are some of the personalities of Audrey's four fur babies?|oldest is relaxed, second is playful, third can be naughty but loves cuddles, youngest is full of life|Oldest: relaxed, wise; Second: ready for games; Third: naughty, loves cuddles; Youngest: full of life, adventurous.|Oldest: relaxed, wise; Second: ready for games; Third: naughty, loves cuddles; Youngest: full of life, adventurous|
|844|GraphRerank|both|仍对|What are some of the personalities of Audrey's four fur babies?|oldest is relaxed, second is playful, third can be naughty but loves cuddles, youngest is full of life|Oldest: relaxed, wise; Second: ready for games; Third: naughty, loves cuddles; Youngest: full of life, adventurous.|Oldest: relaxed, wise; Second: ready for games; Third: naughty, loves cuddles; Youngest: full of life, adventurous|
|844|Rerank|retry|修复|What are some of the personalities of Audrey's four fur babies?|oldest is relaxed, second is playful, third can be naughty but loves cuddles, youngest is full of life|insufficient information|Oldest: relaxed, wise; Second: ready for a game; Third: naughty, loves cuddles; Youngest: full of life, up for adventure.|
|844|Rerank|filter|修复|What are some of the personalities of Audrey's four fur babies?|oldest is relaxed, second is playful, third can be naughty but loves cuddles, youngest is full of life|insufficient information|Oldest: relaxed, wise; Second: ready for games; Third: naughty, loves cuddles; Youngest: full of life, adventurous|
|844|Rerank|both|修复|What are some of the personalities of Audrey's four fur babies?|oldest is relaxed, second is playful, third can be naughty but loves cuddles, youngest is full of life|insufficient information|Oldest: relaxed, wise; Second: ready for games; Third: naughty, loves cuddles; Youngest: full of life, adventurous|
|884|Graph|retry|修复|Which recreational activity was James pursuing on March 16, 2022?|bowling|insufficient information|bowling|
|884|Graph|filter|修复|Which recreational activity was James pursuing on March 16, 2022?|bowling|insufficient information|bowling|
|884|Graph|both|修复|Which recreational activity was James pursuing on March 16, 2022?|bowling|insufficient information|bowling|
|884|Rerank|retry|修复|Which recreational activity was James pursuing on March 16, 2022?|bowling|insufficient information|bowling|
|884|Rerank|filter|修复|Which recreational activity was James pursuing on March 16, 2022?|bowling|insufficient information|bowling|
|884|Rerank|both|修复|Which recreational activity was James pursuing on March 16, 2022?|bowling|insufficient information|bowling|
|890|Rerank|retry|拒答转误答|In which state is the shelter from which James adopted the puppy?|Connecticut.|insufficient information|Stamford|
|890|Rerank|filter|修复|In which state is the shelter from which James adopted the puppy?|Connecticut.|insufficient information|Connecticut|
|890|Rerank|both|修复|In which state is the shelter from which James adopted the puppy?|Connecticut.|insufficient information|Connecticut|
|951|GraphRerank|filter|转拒答|How does James plan to make his dog-sitting app unique?|By allowing users to customize their pup's preferences/needs|James plans to make his dog-sitting app unique by allowing users to add their pup's preferences and needs, customizing it for each owner and pup.|insufficient information|
|951|GraphRerank|both|仍对|How does James plan to make his dog-sitting app unique?|By allowing users to customize their pup's preferences/needs|James plans to make his dog-sitting app unique by allowing users to add their pup's preferences and needs, customizing it for each owner and pup.|Users can add their pup's preferences/needs.|
|951|Rerank|retry|修复|How does James plan to make his dog-sitting app unique?|By allowing users to customize their pup's preferences/needs|insufficient information|Users can add their pup's preferences/needs.|
|951|Rerank|both|修复|How does James plan to make his dog-sitting app unique?|By allowing users to customize their pup's preferences/needs|insufficient information|Users can add their pup's preferences/needs.|
|962|Graph|retry|修复|Why did James embody the appearance of the game character from the woman he saw during a walk?|He found her appearance and eyes amazing.|insufficient information|He was amazed by her eyes and appearance during a walk with his dogs two weeks before April 20, 2022, and remembered her appearance to embody it in the game.|
|962|Graph|both|修复|Why did James embody the appearance of the game character from the woman he saw during a walk?|He found her appearance and eyes amazing.|insufficient information|He was amazed by her eyes and appearance and fell in love at first sight.|
|962|GraphRerank|retry|修复|Why did James embody the appearance of the game character from the woman he saw during a walk?|He found her appearance and eyes amazing.|insufficient information|He was amazed by her eyes and appearance and fell in love at first sight.|
|962|GraphRerank|both|修复|Why did James embody the appearance of the game character from the woman he saw during a walk?|He found her appearance and eyes amazing.|insufficient information|He was amazed by her eyes and appearance and fell in love at first sight.|
|962|Rerank|filter|转拒答|Why did James embody the appearance of the game character from the woman he saw during a walk?|He found her appearance and eyes amazing.|inspired by a stranger's appearance|insufficient information|
|962|Rerank|both|仍对|Why did James embody the appearance of the game character from the woman he saw during a walk?|He found her appearance and eyes amazing.|inspired by a stranger's appearance|He was amazed by her eyes and appearance and fell in love at first sight.|
|963|Graph|filter|仍错|What inspired James to create the game character in the virtual world?|Appearance of a woman he saw during a walk|inspired by Witcher 3|Witcher 3|
|963|Graph|both|仍错|What inspired James to create the game character in the virtual world?|Appearance of a woman he saw during a walk|inspired by Witcher 3|Witcher 3|
|963|GraphRerank|filter|仍对|What inspired James to create the game character in the virtual world?|Appearance of a woman he saw during a walk|inspired by a stranger James saw during a walk with his dogs two weeks before 2022-04-20|A stranger James encountered during a walk with his dogs two weeks before 2022-04-20.|
|963|GraphRerank|both|仍对|What inspired James to create the game character in the virtual world?|Appearance of a woman he saw during a walk|inspired by a stranger James saw during a walk with his dogs two weeks before 2022-04-20|A stranger James encountered during a walk with his dogs two weeks before 2022-04-20.|
|963|Rerank|retry|拒答转误答|What inspired James to create the game character in the virtual world?|Appearance of a woman he saw during a walk|insufficient information|a walk with his dogs two weeks ago (relative to 2022-04-20)|
|963|Rerank|filter|修复|What inspired James to create the game character in the virtual world?|Appearance of a woman he saw during a walk|insufficient information|A stranger James encountered during a walk with his dogs two weeks before 2022-04-20.|
|963|Rerank|both|修复|What inspired James to create the game character in the virtual world?|Appearance of a woman he saw during a walk|insufficient information|A stranger James encountered during a walk with his dogs two weeks before 2022-04-20.|
|991|GraphRerank|retry|修复|What happened to James's puppy during the recent visit to the clinic?|routine examination and vaccination|insufficient information|The puppy had a routine examination and was vaccinated.|
|991|GraphRerank|filter|修复|What happened to James's puppy during the recent visit to the clinic?|routine examination and vaccination|insufficient information|The puppy had a routine examination and was vaccinated.|
|991|GraphRerank|both|修复|What happened to James's puppy during the recent visit to the clinic?|routine examination and vaccination|insufficient information|The puppy had a routine examination and was vaccinated.|
|991|Rerank|filter|仍对|What happened to James's puppy during the recent visit to the clinic?|routine examination and vaccination|The puppy was examined and vaccinated.|The puppy had a routine examination and was vaccinated.|
|991|Rerank|both|仍对|What happened to James's puppy during the recent visit to the clinic?|routine examination and vaccination|The puppy was examined and vaccinated.|The puppy had a routine examination and was vaccinated.|
|1006|Graph|retry|拒答转误答|Why did James sign up for a cooking class?|He wanted to learn something new|insufficient information|I felt that I wanted to learn something new.|
|1006|Graph|both|修复|Why did James sign up for a cooking class?|He wanted to learn something new|insufficient information|to learn something new|
|1006|GraphRerank|filter|转拒答|Why did James sign up for a cooking class?|He wanted to learn something new|to learn something new|insufficient information|
|1006|Rerank|retry|修复|Why did James sign up for a cooking class?|He wanted to learn something new|insufficient information|to learn something new|
|1006|Rerank|both|修复|Why did James sign up for a cooking class?|He wanted to learn something new|insufficient information|to learn something new|
|1049|Graph|filter|仍错|When did Jolene buy her pet Seraphim?|in 2022|2022-01|2022-01-27|
|1049|Graph|both|仍错|When did Jolene buy her pet Seraphim?|in 2022|2022-01|2022-01-27|
|1049|Rerank|filter|仍错|When did Jolene buy her pet Seraphim?|in 2022|2021-08-01|2021|
|1049|Rerank|both|仍错|When did Jolene buy her pet Seraphim?|in 2022|2021-08-01|2021|
|1070|Graph|filter|修复|When did Deborah start the yoga class in the neighborhood?|Friday before 13 March, 2023|2023-02-03|2023-03-10|
|1070|Graph|both|修复|When did Deborah start the yoga class in the neighborhood?|Friday before 13 March, 2023|2023-02-03|2023-03-10|
|1070|Rerank|filter|修复|When did Deborah start the yoga class in the neighborhood?|Friday before 13 March, 2023|2023-07|2023-03-10|
|1070|Rerank|both|修复|When did Deborah start the yoga class in the neighborhood?|Friday before 13 March, 2023|2023-07|2023-03-10|
|1074|GraphRerank|retry|修复|What music pieces does Deborah listen to during her yoga practice?|Savana, Sleep|insufficient information|"Savana," "Sleep"|
|1074|GraphRerank|filter|修复|What music pieces does Deborah listen to during her yoga practice?|Savana, Sleep|insufficient information|"Savana," 'Sleep'|
|1074|GraphRerank|both|修复|What music pieces does Deborah listen to during her yoga practice?|Savana, Sleep|insufficient information|"Savana," 'Sleep'|
|1074|Rerank|filter|仍对|What music pieces does Deborah listen to during her yoga practice?|Savana, Sleep|"Savana," "Sleep"|"Savana," 'Sleep'|
|1074|Rerank|both|仍对|What music pieces does Deborah listen to during her yoga practice?|Savana, Sleep|"Savana," "Sleep"|"Savana," 'Sleep'|
|1123|GraphRerank|retry|修复|What music pieces does Deborah listen to during her yoga practice?|Savana, Sleep|insufficient information|"Savana," "Sleep"|
|1123|GraphRerank|filter|修复|What music pieces does Deborah listen to during her yoga practice?|Savana, Sleep|insufficient information|"Savana," 'Sleep'|
|1123|GraphRerank|both|修复|What music pieces does Deborah listen to during her yoga practice?|Savana, Sleep|insufficient information|"Savana," 'Sleep'|
|1123|Rerank|filter|仍对|What music pieces does Deborah listen to during her yoga practice?|Savana, Sleep|"Savana," "Sleep"|"Savana," 'Sleep'|
|1123|Rerank|both|仍对|What music pieces does Deborah listen to during her yoga practice?|Savana, Sleep|"Savana," "Sleep"|"Savana," 'Sleep'|
|1143|GraphRerank|filter|转拒答|How does Jolene plan to involve local engineers in her idea of teaching STEM to underprivileged kids?|As guest speakers for workshops|Jolene plans to invite local engineers as guest speakers to show kids their career options.|insufficient information|
|1143|GraphRerank|both|仍对|How does Jolene plan to involve local engineers in her idea of teaching STEM to underprivileged kids?|As guest speakers for workshops|Jolene plans to invite local engineers as guest speakers to show kids their career options.|Invite engineers as guest speakers to show kids their career options.|
|1143|Rerank|retry|修复|How does Jolene plan to involve local engineers in her idea of teaching STEM to underprivileged kids?|As guest speakers for workshops|insufficient information|Invite engineers as guest speakers to show kids their career options.|
|1143|Rerank|both|修复|How does Jolene plan to involve local engineers in her idea of teaching STEM to underprivileged kids?|As guest speakers for workshops|insufficient information|Invite engineers as guest speakers to show kids their career options.|
|1161|Graph|retry|修复|Which show did Deborah go to with a friend on 9 April, 2023?|an art show|insufficient information|an art show|
|1161|Graph|both|修复|Which show did Deborah go to with a friend on 9 April, 2023?|an art show|insufficient information|an art show|
|1161|GraphRerank|filter|转拒答|Which show did Deborah go to with a friend on 9 April, 2023?|an art show|an art show|insufficient information|
|1161|Rerank|retry|修复|Which show did Deborah go to with a friend on 9 April, 2023?|an art show|insufficient information|an art show|
|1161|Rerank|both|修复|Which show did Deborah go to with a friend on 9 April, 2023?|an art show|insufficient information|an art show|
|1167|Graph|retry|修复|How does Jolene feel when spending time with Seraphim?|comforted|insufficient information|Jolene feels incredibly peaceful, thankful, connected to nature and herself, cheered up, and comforted.|
|1167|Graph|filter|拒答转误答|How does Jolene feel when spending time with Seraphim?|comforted|insufficient information|comforting|
|1167|Graph|both|拒答转误答|How does Jolene feel when spending time with Seraphim?|comforted|insufficient information|comforting|
|1167|GraphRerank|retry|修复|How does Jolene feel when spending time with Seraphim?|comforted|insufficient information|comforting, peaceful, tranquil|
|1167|GraphRerank|both|拒答转误答|How does Jolene feel when spending time with Seraphim?|comforted|insufficient information|Jolene finds Seraphim funny and Seraphim loves spending time with Jolene.|
|1167|Rerank|filter|转拒答|How does Jolene feel when spending time with Seraphim?|comforted|Jolene feels comforted, calm, and peaceful.|insufficient information|
|1167|Rerank|both|答对转误答|How does Jolene feel when spending time with Seraphim?|comforted|Jolene feels comforted, calm, and peaceful.|Jolene finds Seraphim funny and Seraphim loves spending time with Jolene.|
|1199|Graph|filter|转拒答|What was the new plant Jolene got used as a reminder for on 30 August, 2023?|To nurture herself and embrace fresh starts|to nurture herself and embrace fresh starts|insufficient information|
|1199|Graph|both|仍对|What was the new plant Jolene got used as a reminder for on 30 August, 2023?|To nurture herself and embrace fresh starts|to nurture herself and embrace fresh starts|to nurture myself and embrace fresh starts|
|1199|GraphRerank|filter|转拒答|What was the new plant Jolene got used as a reminder for on 30 August, 2023?|To nurture herself and embrace fresh starts|to nurture herself and embrace fresh starts|insufficient information|
|1199|GraphRerank|both|仍对|What was the new plant Jolene got used as a reminder for on 30 August, 2023?|To nurture herself and embrace fresh starts|to nurture herself and embrace fresh starts|to nurture myself and embrace fresh starts|
|1199|Rerank|filter|修复|What was the new plant Jolene got used as a reminder for on 30 August, 2023?|To nurture herself and embrace fresh starts|insufficient information|to nurture herself and embrace fresh starts|
|1199|Rerank|both|修复|What was the new plant Jolene got used as a reminder for on 30 August, 2023?|To nurture herself and embrace fresh starts|insufficient information|to nurture herself and embrace fresh starts|
|1216|GraphRerank|retry|修复|What new activity did Deborah and her neighbor organize for the community on 16 September, 2023?|Free gardening class|insufficient information|free gardening class|
|1216|GraphRerank|filter|修复|What new activity did Deborah and her neighbor organize for the community on 16 September, 2023?|Free gardening class|insufficient information|free gardening class|
|1216|GraphRerank|both|修复|What new activity did Deborah and her neighbor organize for the community on 16 September, 2023?|Free gardening class|insufficient information|free gardening class|
|1232|Rerank|filter|修复|When did Evan go to Jasper with his family?|weekend before May 24, 2023|2023-07|2023-05-20|
|1232|Rerank|both|修复|When did Evan go to Jasper with his family?|weekend before May 24, 2023|2023-07|2023-05-20|
|1392|Rerank|filter|转拒答|Would Calvin enjoy performing at the Hollywood Bowl?|Yes; because he enjoys the rush of performing onstage to large crowds|Yes|insufficient information|
|1392|Rerank|both|转拒答|Would Calvin enjoy performing at the Hollywood Bowl?|Yes; because he enjoys the rush of performing onstage to large crowds|Yes|insufficient information|
|1463|Graph|retry|修复|What was Calvin excited to do after getting his car fixed on 7 July, 2023?|get back on the road|insufficient information|cruising around|
|1463|Graph|both|修复|What was Calvin excited to do after getting his car fixed on 7 July, 2023?|get back on the road|insufficient information|cruising around|
|1463|GraphRerank|filter|转拒答|What was Calvin excited to do after getting his car fixed on 7 July, 2023?|get back on the road|cruising around|insufficient information|
|1463|Rerank|retry|修复|What was Calvin excited to do after getting his car fixed on 7 July, 2023?|get back on the road|insufficient information|cruising around|
|1463|Rerank|filter|修复|What was Calvin excited to do after getting his car fixed on 7 July, 2023?|get back on the road|insufficient information|cruising around|
|1463|Rerank|both|修复|What was Calvin excited to do after getting his car fixed on 7 July, 2023?|get back on the road|insufficient information|cruising around|
|1471|Graph|filter|仍对|What kind of modifications has Dave been working on in the car mod workshop?|engine swaps, suspension modifications, and body modifications|engine swaps, suspension modifications, body modifications|Engine swaps, suspension modifications, and body modifications|
|1471|Graph|both|仍对|What kind of modifications has Dave been working on in the car mod workshop?|engine swaps, suspension modifications, and body modifications|engine swaps, suspension modifications, body modifications|Engine swaps, suspension modifications, and body modifications|
|1471|GraphRerank|filter|仍对|What kind of modifications has Dave been working on in the car mod workshop?|engine swaps, suspension modifications, and body modifications|engine swaps, suspension modifications, body modifications|Engine swaps, suspension modifications, and body modifications|
|1471|GraphRerank|both|仍对|What kind of modifications has Dave been working on in the car mod workshop?|engine swaps, suspension modifications, and body modifications|engine swaps, suspension modifications, body modifications|Engine swaps, suspension modifications, and body modifications|
|1471|Rerank|filter|修复|What kind of modifications has Dave been working on in the car mod workshop?|engine swaps, suspension modifications, and body modifications|engine swaps, suspension modifications, body modifications, custom exhaust, performance upgrades|Engine swaps, suspension modifications, and body modifications|
|1471|Rerank|both|修复|What kind of modifications has Dave been working on in the car mod workshop?|engine swaps, suspension modifications, and body modifications|engine swaps, suspension modifications, body modifications, custom exhaust, performance upgrades|Engine swaps, suspension modifications, and body modifications|
|1487|Graph|filter|转拒答|Which Disney movie did Dave mention as one of his favorites?|Ratatouille|Ratatouille|insufficient information|
|1487|GraphRerank|filter|转拒答|Which Disney movie did Dave mention as one of his favorites?|Ratatouille|Ratatouille|insufficient information|
|1487|GraphRerank|both|转拒答|Which Disney movie did Dave mention as one of his favorites?|Ratatouille|Ratatouille|insufficient information|
|1487|Rerank|retry|修复|Which Disney movie did Dave mention as one of his favorites?|Ratatouille|insufficient information|Ratatouille|
|1487|Rerank|both|修复|Which Disney movie did Dave mention as one of his favorites?|Ratatouille|insufficient information|Ratatouille|
|1510|Graph|retry|修复|What is the toughest part of car restoration according to Dave?|Paying extra attention to detail|insufficient information|Paying extra attention to detail|
|1510|Graph|both|修复|What is the toughest part of car restoration according to Dave?|Paying extra attention to detail|insufficient information|Paying extra attention to detail|
|1510|GraphRerank|filter|转拒答|What is the toughest part of car restoration according to Dave?|Paying extra attention to detail|Paying extra attention to detail|insufficient information|
|1510|Rerank|retry|修复|What is the toughest part of car restoration according to Dave?|Paying extra attention to detail|insufficient information|Paying extra attention to detail|
|1510|Rerank|both|修复|What is the toughest part of car restoration according to Dave?|Paying extra attention to detail|insufficient information|Paying extra attention to detail|
|1511|Graph|filter|仍对|What does Calvin believe makes an artist create something extraordinary?|Paying attention to small details|Paying attention to small details|Calvin believes paying attention to small details makes an artist create something extraordinary.|
|1511|Graph|both|仍对|What does Calvin believe makes an artist create something extraordinary?|Paying attention to small details|Paying attention to small details|Calvin believes paying attention to small details makes an artist create something extraordinary.|
|1511|GraphRerank|retry|修复|What does Calvin believe makes an artist create something extraordinary?|Paying attention to small details|insufficient information|Paying attention to small details|
|1511|GraphRerank|filter|修复|What does Calvin believe makes an artist create something extraordinary?|Paying attention to small details|insufficient information|Calvin believes paying attention to small details makes an artist create something extraordinary.|
|1511|GraphRerank|both|修复|What does Calvin believe makes an artist create something extraordinary?|Paying attention to small details|insufficient information|Calvin believes paying attention to small details makes an artist create something extraordinary.|
|1511|Rerank|filter|仍对|What does Calvin believe makes an artist create something extraordinary?|Paying attention to small details|Paying attention to small details|Calvin believes paying attention to small details makes an artist create something extraordinary.|
|1511|Rerank|both|仍对|What does Calvin believe makes an artist create something extraordinary?|Paying attention to small details|Paying attention to small details|Calvin believes paying attention to small details makes an artist create something extraordinary.|
|1531|Graph|retry|拒答转误答|What did Calvin discuss with the cool artist he met at the gala?|Music and art|insufficient information|working together on new music|
|1531|GraphRerank|filter|答对转误答|What did Calvin discuss with the cool artist he met at the gala?|Music and art|music and art|music and art, favorite artists, power of music|
|1531|GraphRerank|both|答对转误答|What did Calvin discuss with the cool artist he met at the gala?|Music and art|music and art|music and art, favorite artists, power of music|
|1531|Rerank|retry|修复|What did Calvin discuss with the cool artist he met at the gala?|Music and art|insufficient information|music and art, favorite artists, and how the power of music connects us all|
|1531|Rerank|filter|拒答转误答|What did Calvin discuss with the cool artist he met at the gala?|Music and art|insufficient information|music and art, favorite artists, power of music|
|1531|Rerank|both|拒答转误答|What did Calvin discuss with the cool artist he met at the gala?|Music and art|insufficient information|music and art, favorite artists, power of music|
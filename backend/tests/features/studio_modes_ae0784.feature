Feature: Every studio offers the modes that make sense for it (AE-0784)
  The personal studio teaches, tells a story or shows curiosities, besides the news and
  the point of view. A company also shows curiosities. The chosen mode, persona and style
  reach the texts and the look of the carousel, not only the form.

  Scenario: The personal studio stores each added mode with its choices
    Given the personal studio, a persona, a theme and an image style
    When an educational, a story or a curiosities carousel is created
    Then the carousel keeps the mode, the persona, the theme and the image style
    And it gets the slide contract of its mode

  Scenario: The added modes write with their own prompts
    Given a personal carousel of an added mode and a persona
    When its outline, slides and caption are written
    Then every prompt comes from the pack of that mode
    And the persona's voice is in the prompts that write the slides
    And no prompt compares the topic with software

  Scenario: The chosen mode decides the slides
    Given the contracts of the story and of the curiosities modes
    When they are sized to seven or eight slides
    Then a story runs from the scene to its meaning without a list
    And a curiosities deck has four or five facts and a recap

  Scenario: A curiosity names its source
    Given a curiosities carousel without sources
    When its outline is requested
    Then a clear error is raised and no model is called

  Scenario: A story may come from the brief alone
    Given a story carousel without sources
    When its outline is requested
    Then the outline is written from the brief

  Scenario: A company is not offered a story
    Given a company studio, whose voice is institutional
    When a story carousel is created
    Then it is refused and nothing is stored

  Scenario: A company offers curiosities
    Given a company studio
    When a curiosities carousel is created
    Then it is stored with the company's own look

  Scenario: The modes a studio already had keep their texts
    Given the prompts of the pack a company used before
    When the new pack writes the same educational or news slide
    Then the text is the same

  Scenario: Existing carousels do not change
    Given a personal carousel in news or point of view mode
    When its prompts are chosen
    Then they come from the pack it always had

  Scenario: The slide shows its source
    Given a personal carousel whose slide names a source
    When the slide is drawn in Portuguese and in English
    Then the name of the source is on it, in each layout
    And a slide without a source is drawn as before

  Scenario: The source is edited like the other texts
    Given a finished personal carousel in the editor
    When a person writes the name of a source another way
    Then the slide shows the new name and still names the same source
    And an empty or a too long name is held and never stored

  Scenario: A company's checked source stays as it was checked
    Given a company's carousel in the editor
    When its slides are opened
    Then the source is not offered as a text

  Scenario: The mode decides the structure and the persona the voice
    Given a persona who likes pairs of myth and fact
    When a slide of an added mode is rewritten or scored
    Then the guide keeps the order and the facts and refuses that habit
    And the rewriter is told the title and the facts of the slide

  Scenario: The personas of the older modes keep their guide
    Given a news or point of view carousel
    When its text is rewritten in the persona's voice
    Then the guide and the request are the ones it always had

  Scenario: The outline can weigh its sources
    Given two sources that disagree about a date
    When the outline of an added mode is requested
    Then each source says where it was read
    And the prompt asks for the more reliable one, never for both
    And an older mode gets its sources as before

  Scenario: The slide is written in the voice of its persona
    Given a persona with texts of their own
    When a slide of an added mode is written
    Then the writer gets the persona's guide, for the text and for each point
    And it is told to say what the facts show, and not to copy the plan

  Scenario: A slide without the voice is said again
    Given a slide of an added mode scored under the persona limit
    When the slides are prepared for a person
    Then the slide is said again, at most three times, with what the judge noted
    And each try sees the last one and the names or numbers it lost or added
    And each try knows how long the text may be
    And the new text stays only when it scores higher
    And a text that a person wrote is never touched

  Scenario: A text is judged at the length it will have
    Given a slide of an added mode whose text is longer than its limit
    When it is said again in the voice of its persona
    Then a new text that is too long is not kept and the next try knows by how much
    And one that fits takes its place, unless only the old one passed
    And each try is logged with its carousel

  Scenario: A new text is read for made-up experiences too
    Given a slide that was said again in the voice of its persona
    When its new text tells what nobody told
    Then that is corrected and the slide is scored as it is then

  Scenario: Every persona shares the added modes
    Given a persona that is not the studio's own
    When it writes an educational, story or curiosities carousel
    Then the prompts are the ones of the mode, which name no trade
    And in the older modes they are the ones of the author

  Scenario: A correction of the research stands above the sources
    Given a brief that begins with the corrections of the research
    When the outline or the opening lines of an added mode are requested
    Then the prompt puts them above the topic and the sources

  Scenario: A story slide tells something that happened
    Given sources that say little
    When a story is planned and written
    Then each step has an action and a detail that its title does not say
    And no event is told on two slides

  Scenario: A rewrite keeps the names and the numbers
    Given a slide put in the persona's voice
    When a name or a number got lost or appeared
    Then the text from before stays

  Scenario: The fix of a slide knows its plan
    Given a slide of an added mode that a person asks to fix
    When it is rewritten
    Then the request has the approved plan of the slide
    And the older modes and the companies are asked as before

  Scenario: A video or a post is the last source
    Given a museum's page and a video that tell the same fact
    When the outline of an added mode is requested
    Then the video is marked as the last resort

  Scenario: The reader is not put into the story
    Given a story of the past
    When its cover is requested
    Then the prompt asks who did what and refuses "you see"

Feature: Review and publish a carousel on one page
  As a person who makes carousels
  I want to review, approve and publish on one page
  So that I see the slides large and decide next to them

  # Slides ------------------------------------------------------------

  Scenario: The slides show one large and the others as thumbnails
    Given a carousel of 3 slides at the final review
    When the page opens
    Then slide 1 is large and the bar says "Slide 1 de 3"
    And a click on thumbnail 3 shows slide 3

  Scenario: The language switch changes the slides and the LinkedIn post
    When the person chooses EN
    Then the slides, the PDF and the LinkedIn post are the English ones
    And the caption tab says that the caption is published in Portuguese only

  Scenario: A slide that is not drawn yet says so
    When the picture of a slide cannot be loaded
    Then its place says that the slide is not drawn yet

  Scenario: The slides open in the editor
    Then "Abrir no editor" leads to the slide editor of the carousel

  # Before the approval -----------------------------------------------

  Scenario: What the reviewer found leads to its slide
    Given a warning about slide 2
    Then the side column shows it with "Ver slide 2" and the thumbnail is marked
    And the link shows slide 2 large

  Scenario: The names of the team do not load
    Given the studio's team cannot be read
    When the page opens
    Then the side column is headed "Revisão feita"

  Scenario: Nothing to look at
    Given a carousel without warnings
    Then the reviewer says that everything is in order

  Scenario: The scores are listed when there are any
    Given scores for two criteria
    Then "Notas" lists both, the one below its minimum in red
    And without scores "Notas" does not show

  Scenario: A company's low score holds the approval
    Given a company's carousel with a score below the minimum
    Then the page says that the approval waits for it, on top and under the button
    And the approval stays possible, because it scores the texts again

  Scenario: A person approves below the minimum with a reason
    Given two reviews in a row failed
    Then the page offers to approve with a written reason

  Scenario: Approving does not publish
    When the person approves
    Then the approval is sent once and no channel is called

  Scenario: Asking for changes sends the words and the step
    When the person writes a wish and sends it
    Then the workflow gets the words and the chosen step
    And an empty wish is not sent and says why

  Scenario: A blocked text closes the approval
    Given a violation that blocks
    Then "Aprovar carrossel" is closed and says why

  # After the approval ------------------------------------------------

  Scenario: The channels show after the approval
    Given an approved carousel of the personal studio
    Then the side column offers Instagram, LinkedIn, site and blog, and files

  Scenario: The caption is published on Instagram
    When the person clicks "Publicar agora"
    Then the saved caption is sent and the block says how it went

  Scenario: An Instagram post that failed can be tried again
    Given the last Instagram post failed
    Then the block says why and offers "Tentar de novo"

  Scenario: The server refuses to publish
    When the server refuses the post
    Then the block says in plain words that the publishing failed
    And it does not show the server's own error

  Scenario: The server says why it does not publish
    Given the server refuses the post with a reason the page knows
    Then the block says that reason in the language of the page

  Scenario: An Instagram post that is out links to it
    Given the carousel is on Instagram
    Then the block says so with a link to the post
    And it does not offer to publish it again

  Scenario: The Instagram post is scheduled, moved and cancelled
    When the person schedules a time
    Then the block shows it with "Mudar horário" and "Cancelar"

  Scenario: A text over the limit cannot be published
    Given a caption of more than 2,200 characters
    Then its counter is red and publishing is closed

  Scenario: LinkedIn is posted by hand
    Then the LinkedIn block lists the steps with the text, the PDF and LinkedIn itself

  Scenario: The carousel is published on the site
    When the person clicks "Publicar no site"
    Then the block says that the carousel is on the site with a link to its page

  Scenario: The carousel is taken off the site
    Given a carousel on the site
    When the person clicks "Tirar do site"
    Then the page asks first and says what stays online
    And after "Tirar do site" the block offers "Publicar no site" again

  Scenario: Taking the carousel off the site fails
    When the request is refused
    Then the question stays open and says so

  Scenario: The files are made again
    When the person clicks "Refazer arquivos"
    Then the texts are checked, the files are made again and the new ones are shown

  Scenario: The files wait for a running step
    Given a step of the carousel is running
    When the person clicks "Refazer arquivos"
    Then the page says to wait and makes nothing

  # Companies ---------------------------------------------------------

  Scenario: Publication is off
    Given a company that may not publish
    Then the files come first and "Publicar" says that publication is off

  Scenario: A company that may publish
    Given a company with publication on
    Then it gets the same Instagram block and no LinkedIn or blog

  # Texts -------------------------------------------------------------

  Scenario: The texts are read only until they are edited
    Then the caption shows as text with its length and hashtags
    And "Editar legenda" opens the editor with "Salvar"

  Scenario: Unsaved texts wait
    Given an edited caption that is not saved
    Then approving, asking for changes, publishing, copying and the blog post are closed
    And leaving the page or the step asks first

  Scenario: Earlier versions are next to the text
    When the person opens "Versões anteriores"
    Then the versions show with "Restaurar"

  # When there is nothing to decide -----------------------------------

  Scenario: The run failed
    Then the side column shows what failed and how to try again

  Scenario: A step is running
    Then the side column shows who works on it and offers no decision

  Scenario: The carousel is not at the final review yet
    When the person opens the step
    Then the page says which step the carousel is at

  Scenario: The old addresses open the page
    When the person opens the old publish address or "?step=publish"
    Then the review and publish page opens

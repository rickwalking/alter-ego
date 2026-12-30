Feature: News carousels of the autopilot get a found picture on the cover
  A run about news shows the news on slide 1, with its credit, and never a generated person.

  # The topic
  Scenario: A topic asks for a found cover with searches in both languages
    Given a topic with two keyword sets
    When the scout posts it
    Then the topic is accepted and its searches are stored

  Scenario: A topic without the new field is accepted as before
    Given a topic of an old client with a cover asset
    When the scout posts it
    Then the topic is accepted

  Scenario Outline: A search that is not plain words rejects that topic only
    Given two topics, one with the search "<words>"
    When the scout posts them
    Then only that topic is rejected and the reason names the search

    Examples:
      | words                |
      | https://example.com  |
      | <blank>              |

  Scenario: Too many or too long searches are refused for the batch
    Given a topic with five keyword sets
    When the scout posts it
    Then the answer is a validation error

  # Who gets one
  Scenario Outline: Which topics get a found cover
    Given a topic of mode "<mode>" that <wish> a found cover
    Then the run <gets> a found cover

    Examples:
      | mode          | wish          | gets         |
      | news_analysis | does not name | gets         |
      | pov_news      | does not name | gets         |
      | pov           | asks for      | gets         |
      | pov           | does not name | does not get |

  Scenario: A found cover starts no cover generation
    Given a news run
    When the runner starts its carousel
    Then no cover generation is scheduled

  Scenario: A news opinion starts without a photo of the person
    Given a pov_news run of an owner without photos
    When the runner starts its carousel
    Then the carousel is created with the found cover

  # The order
  Scenario: The screenshot of the source comes first
    Given a news run whose topic has a screenshot
    When its cover is chosen
    Then slide 1 is the screenshot and no library is asked

  Scenario: A generated picture of the bot is not used by itself
    Given a news run whose topic has a generated picture
    When its cover is chosen
    Then a photo is searched

  Scenario: A photo of a free library comes next
    Given a news run and a photo that fits
    When its cover is chosen
    Then slide 1 is that photo with its credit

  Scenario: A designed cover when no photo fits
    Given a news run and no photo that fits
    When its cover is chosen
    Then slide 1 is a designed cover without a credit

  Scenario: The search is done once for a run
    Given a news run whose cover was searched
    When its start is tried again
    Then no library is asked again

  # Choosing
  Scenario Outline: A photo the rules refuse
    Given a photo that is <problem>
    Then it may not be the cover

    Examples:
      | problem                        |
      | a drawing                      |
      | loosely linked                 |
      | of a private person            |
      | of a person not in the news    |
      | of that person beside another  |
      | of another company             |
      | misleading                     |
      | weak as a cover                |

  Scenario: A person the news is about may be on the cover
    Given a photo of the person the news names, alone
    Then it may be the cover

  Scenario: A photo of the news itself comes before one of its kind
    Given a photo of the company and a better one of a data center
    Then the photo of the company comes first

  Scenario: A model that cannot see is noticed
    Given a model that does not read the number on the sign
    When it looks at the photos
    Then none of its answers counts

  Scenario: A photo whose library does not say the words is not looked at
    Given a photo with another title and a drawing
    When the libraries are searched
    Then neither is shown to the model

  Scenario: The model writes searches when those of the bot find nothing
    Given searches of the bot without a photo that fits
    When the finder goes on
    Then it searches with the words of the model and asks Openverse once

  Scenario: Pixabay is never asked
    Given a shelf with every library
    When the libraries are searched
    Then Pixabay is not asked

  Scenario: A failed model or library does not stop the run
    Given a library that fails and a model that fails
    When the finder searches
    Then it finds nothing and raises nothing

  Scenario: A photo that is no longer free is passed over
    Given two photos that fit and the first one lost its licence
    When the cover is chosen
    Then slide 1 is the second photo

  # On the slide
  Scenario Outline: The credit is on slide 1 in the language of the slide
    Given a carousel with a found photo in the design "<design>"
    When slide 1 is drawn in both languages
    Then the credit is there once, in that language

    Examples:
      | design           |
      | studio news      |
      | studio opinion   |
      | parede_de_numeros |

  Scenario: Another picture of the editor takes the credit away
    Given a carousel with a found photo
    When a person puts another picture on slide 1
    Then the credit of the found photo is gone

  # The review
  Scenario: The review names the cover and its credit
    Given a run with a found photo
    When the review is sent
    Then it says the author, the licence and the page

  Scenario: The review of a company carries the note on rights
    Given a run of a company with a found photo
    When the review is sent
    Then it carries the note on rights

  Scenario: Another photo
    Given a run with two photos that fit
    When the owner taps "outra foto"
    Then slide 1 shows the second photo and the button is gone

  Scenario: The number of changes is limited
    Given a run whose photo was changed three times
    Then the button for another photo is not there

  Scenario: A designed cover instead
    Given a run with a found photo
    When the owner taps "capa desenhada"
    Then slide 1 shows the designed cover

  Scenario: The person's own photo instead
    Given a pov_news run of an owner with a photo
    When the owner taps "minha foto"
    Then slide 1 shows that photo

  Scenario: No button for a photo the person does not have
    Given a run of an owner without photos
    Then the button for the own photo is not there

  Scenario: A tap that comes too late changes nothing
    Given a run that is no longer in review
    When the owner taps "outra foto"
    Then nothing changes and the owner is told

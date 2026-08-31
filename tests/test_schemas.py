from schemas import Capacity, Person, ProjectData, TitleEntry


def test_bilingual_positions_round_trip_without_changing_capacities():
    person = Person(
        id="p1",
        name_en="Example Signatory",
        title_en="Executive Director and Chief Executive Officer (CEO)",
        title_cn="执行董事、首席执行官",
        positions=[
            TitleEntry(id="executive_director", title_en="Executive Director", title_cn="执行董事"),
            TitleEntry(
                id="chief_executive_officer",
                title_en="Chief Executive Officer (CEO)",
                title_cn="首席执行官",
            ),
        ],
        capacities=[Capacity(role="executive_director"), Capacity(role="senior_management")],
    )
    project = ProjectData(
        project_name="Project Test",
        issuer_entity_id="issuer",
        people=[person],
        custom_titles=[
            TitleEntry(
                id="custom-strategy",
                title_en="Chief Strategy Officer",
                title_cn="首席战略官",
                custom=True,
            )
        ],
    )

    restored = ProjectData.model_validate_json(project.model_dump_json())

    assert [item.title_cn for item in restored.people[0].positions] == ["执行董事", "首席执行官"]
    assert [item.role for item in restored.people[0].capacities] == ["executive_director", "senior_management"]
    assert restored.custom_titles[0].title_en == "Chief Strategy Officer"

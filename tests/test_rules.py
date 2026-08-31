from schemas import ProjectData, Entity, Person, Capacity, Counsel
from rules import checklist_items, docs_for_capacity, effective_capacities, preview_rows


def base_project():
    return ProjectData(
        project_name="Test",
        issuer_entity_id="issuer",
        issuer_counsel=Counsel(name="Issuer Counsel", abbreviation="IC"),
        sponsor_counsel=Counsel(name="Sponsor Counsel", abbreviation="SC"),
        entities=[Entity(id="issuer", name_en="Issuer Ltd.", name_cn="发行人", entity_type="issuer")],
    )


def test_former_director_always_has_ddq_and_litigation():
    project = base_project()
    person = Person(id="p1", name_en="Former Director", name_cn="离任董事", current_status="former", capacities=[Capacity(role="former_director")])
    keys = [r.key for r in docs_for_capacity(project, person, person.capacities[0])]
    assert keys == ["former_ddq", "former_litigation"]


def test_pure_senior_management_has_no_training_by_default():
    project = base_project()
    person = Person(id="p2", name_en="Senior", name_cn="高管", capacities=[Capacity(role="senior_management")])
    keys = [r.key for r in docs_for_capacity(project, person, person.capacities[0])]
    assert "training_attendance" not in keys
    assert "training_test" not in keys
    assert "director_training_confirmation" not in keys


def test_optional_senior_management_training():
    project = base_project()
    project.options.include_senior_management_training = True
    project.options.include_optional_senior_management_training_confirmation = True
    person = Person(id="p3", name_en="Senior", name_cn="高管", capacities=[Capacity(role="senior_management")])
    keys = [r.key for r in docs_for_capacity(project, person, person.capacities[0])]
    assert "training_attendance" in keys
    assert "training_test" in keys
    assert "senior_training_confirmation_optional" in keys


def test_director_supersedes_senior_management_and_uses_combined_ddq():
    project = base_project()
    person = Person(
        id="p4",
        name_en="Director Senior",
        name_cn="董事高管",
        capacities=[
            Capacity(role="executive_director"),
            Capacity(role="senior_management"),
        ],
    )
    project.people = [person]

    assert [c.role for _, c in effective_capacities(person)] == ["executive_director"]
    director_keys = [r.key for r in docs_for_capacity(project, person, person.capacities[0])]
    senior_keys = [r.key for r in docs_for_capacity(project, person, person.capacities[1])]
    assert "director_senior_ddq" in director_keys
    assert "director_ddq" not in director_keys
    assert senior_keys == []
    assert all(row["role"] == "executive_director" for row in preview_rows(project))


def test_checklist_numbering_continues_across_capacities_and_entities():
    project = base_project()
    project.entities.extend([
        Entity(id="cs1", name_en="Shareholder One", entity_type="controlling_shareholder"),
        Entity(id="cs2", name_en="Shareholder Two", entity_type="controlling_shareholder"),
    ])
    project.people = [
        Person(
            id="p5",
            name_en="Issuer Director",
            capacities=[
                Capacity(role="issuer_representative"),
                Capacity(role="executive_director"),
            ],
        ),
        Person(
            id="p6",
            name_en="Shareholder Representative",
            capacities=[
                Capacity(role="controlling_shareholder_representative", represented_entity_id="cs1"),
                Capacity(role="controlling_shareholder_representative", represented_entity_id="cs2"),
            ],
        ),
    ]

    items = checklist_items(project)
    first_refs = [item.reference for item in items if item.person_index == 0]
    second_refs = [item.reference for item in items if item.person_index == 1]
    assert first_refs == [f"A{i}" for i in range(1, 17)]
    assert second_refs == [f"B{i}" for i in range(1, 11)]

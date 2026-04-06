"""Shared test fixtures for backend tests."""

import pytest

SAMPLE_ADF_PIPELINE = {
    "name": "SampleADFPipeline",
    "properties": {
        "activities": [
            {
                "name": "CopyFromSQL",
                "type": "Copy",
                "dependsOn": [],
                "inputs": [{"referenceName": "SqlSource"}],
                "outputs": [{"referenceName": "BlobSink"}],
                "policy": {"retry": 3, "timeout": "01:00:00"},
                "typeProperties": {
                    "source": {"type": "SqlSource", "sqlReaderQuery": "SELECT * FROM orders WHERE date > @lastDate"},
                    "sink": {"type": "BlobSink"},
                },
            },
            {
                "name": "TransformData",
                "type": "DataFlow",
                "dependsOn": [{"activity": "CopyFromSQL", "dependencyConditions": ["Succeeded"]}],
                "policy": {},
                "typeProperties": {},
            },
            {
                "name": "LoadToWarehouse",
                "type": "Copy",
                "dependsOn": [{"activity": "TransformData", "dependencyConditions": ["Succeeded"]}],
                "inputs": [{"referenceName": "StagingBlob"}],
                "outputs": [{"referenceName": "WarehouseTable"}],
                "policy": {},
                "typeProperties": {
                    "source": {"type": "BlobSource"},
                    "sink": {"type": "SqlSink"},
                },
            },
        ],
        "parameters": {"env": {"type": "String", "defaultValue": "dev"}},
        "variables": {},
    },
}

SAMPLE_ADF_PIPELINE_NO_PARAMS = {
    "name": "NoParamsPipeline",
    "properties": {
        "activities": [
            {
                "name": "FullCopy",
                "type": "Copy",
                "dependsOn": [],
                "policy": {},
                "typeProperties": {
                    "source": {"type": "SqlSource"},
                    "sink": {"type": "BlobSink"},
                },
            },
        ],
        "parameters": {},
        "variables": {},
    },
}

SAMPLE_SYNAPSE_PIPELINE = {
    "name": "SynapsePipeline",
    "type": "Microsoft.Synapse/pipelines",
    "properties": {
        "activities": [
            {
                "name": "RunStoredProc",
                "type": "SqlPoolStoredProcedureActivity",
                "dependsOn": [],
                "typeProperties": {"storedProcedureName": "usp_LoadData"},
                "linkedServiceName": {"referenceName": "SynapsePool"},
            },
            {
                "name": "RunNotebook",
                "type": "SynapseNotebook",
                "dependsOn": [{"activity": "RunStoredProc", "dependencyConditions": ["Succeeded"]}],
                "typeProperties": {"notebook": {"referenceName": "ETL_Notebook"}},
                "linkedServiceName": {"referenceName": "SparkPool"},
            },
        ],
        "parameters": {},
        "variables": {},
    },
}

SAMPLE_LOGIC_APP = {
    "name": "SampleLogicApp",
    "properties": {
        "definition": {
            "triggers": {
                "manual": {"type": "Request", "kind": "Http", "inputs": {}},
            },
            "actions": {
                "GetData": {
                    "type": "Http",
                    "runAfter": {},
                    "inputs": {"method": "GET", "uri": "https://api.example.com/data"},
                },
                "ProcessData": {
                    "type": "Compose",
                    "runAfter": {"GetData": ["Succeeded"]},
                    "inputs": {},
                },
                "SendResponse": {
                    "type": "Response",
                    "runAfter": {"ProcessData": ["Succeeded"]},
                    "inputs": {},
                },
            },
            "parameters": {},
        }
    },
}

package main

import (
    "encoding/json"
    "fmt"
    "github.com/hyperledger/fabric-contract-api-go/contractapi"
)

type SmartContract struct {
    contractapi.Contract
}

type Document struct {
    StudentID    string `json:"studentID"`
    DocumentHash string `json:"documentHash"`
    Status       string `json:"status"`
    AdminID      string `json:"adminID"`
}

func (s *SmartContract) InitLedger(ctx contractapi.TransactionContextInterface) error {
    return nil
}

func (s *SmartContract) UploadDocument(ctx contractapi.TransactionContextInterface, studentID string, documentHash string) error {
    doc := Document{
        StudentID:    studentID,
        DocumentHash: documentHash,
        Status:       "Pending",
        AdminID:      "",
    }
    docJSON, err := json.Marshal(doc)
    if err != nil {
        return err
    }
    return ctx.GetStub().PutState(studentID+"_"+documentHash, docJSON)
}

func (s *SmartContract) VerifyDocument(ctx contractapi.TransactionContextInterface, studentID string, documentHash string, adminID string, status string) error {
    docBytes, err := ctx.GetStub().GetState(studentID+"_"+documentHash)
    if err != nil || docBytes == nil {
        return fmt.Errorf("document not found")
    }

    doc := Document{}
    err = json.Unmarshal(docBytes, &doc)
    if err != nil {
        return err
    }

    doc.Status = status
    doc.AdminID = adminID

    docJSON, err := json.Marshal(doc)
    if err != nil {
        return err
    }

    err = ctx.GetStub().PutState(studentID+"_"+documentHash, docJSON)
    if err != nil {
        return err
    }

    // Emit event for notification
    err = ctx.GetStub().SetEvent("VerificationEvent", []byte(fmt.Sprintf(`{"studentID":"%s","documentHash":"%s","status":"%s"}`, studentID, documentHash, status)))
    return err
}

func (s *SmartContract) QueryDocument(ctx contractapi.TransactionContextInterface, studentID string, documentHash string) (*Document, error) {
    docBytes, err := ctx.GetStub().GetState(studentID+"_"+documentHash)
    if err != nil || docBytes == nil {
        return nil, fmt.Errorf("document not found")
    }

    doc := Document{}
    err = json.Unmarshal(docBytes, &doc)
    if err != nil {
        return nil, err
    }
    return &doc, nil
}

func main() {
    chaincode, err := contractapi.NewChaincode(&SmartContract{})
    if err != nil {
        fmt.Printf("Error creating chaincode: %v", err)
        return
    }
    if err := chaincode.Start(); err != nil {
        fmt.Printf("Error starting chaincode: %v", err)
    }
}